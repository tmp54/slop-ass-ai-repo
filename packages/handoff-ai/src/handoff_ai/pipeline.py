"""Real AI pipeline (Anthropic SDK). The backend enables it with AI_PIPELINE=app.ai.pipeline:Pipeline.

The pipeline only returns data. It never changes handoff state and never declares anything verified or complete.
"""

import logging
import re
from collections.abc import Callable
from typing import Any

import anthropic
from pydantic import BaseModel, ValidationError

from handoff_ai.github import GitHubContent, fetch_github_content
from handoff_ai.interface import AIPipelineError, BriefDraft, LinkReference
from handoff_ai.prompts import COMPARE_RESTATEMENT_VERSION, DRAFT_BRIEF_VERSION, MAX_TOKENS, MODEL, load_prompt

log = logging.getLogger(__name__)

MAX_QUESTIONS = 10


# The reply models below are the single source of the reply's structure (D-026): their JSON schema goes to the
# model as `output_config.format`. They own structure only. What each field means lives in the active prompt's
# `Fields` list, so a wording change is a new prompt version. Keep docstrings and `Field(description=...)` off
# them: both reach the model through the schema.


class ReferenceNote(BaseModel):
    url: str
    note: str


# What the model must return. References and fetch gaps are merged in by code.
class DraftOutput(BaseModel):
    progress: str
    decisions: list[str]
    remaining_tasks: list[str]
    blockers: list[str]
    reference_notes: list[ReferenceNote]
    gaps: list[str]


class ComparisonOutput(BaseModel):
    misunderstandings: list[str]


def _clean(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        item = item.strip()
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _fence(text: str, tag: str) -> str:
    """Neutralise any attempt to close/open our data tags from inside untrusted text."""
    return re.sub(rf'</?\s*{re.escape(tag)}[^>]*>', '[tag removed]', text, flags=re.IGNORECASE)


def _render_github(content: GitHubContent) -> str:
    parts = [f'Type: {content.kind}', f'Title: {content.title}', f'Description:\n{content.body or "(empty)"}']
    if content.comments:
        parts.append('Comments:\n' + '\n---\n'.join(content.comments))
    if content.files:
        parts.append('Changed files:\n' + '\n'.join(content.files))
    if content.patches:
        parts.append(
            'Truncated diff snippets:\n' + '\n'.join(f'## {name}\n{patch}' for name, patch in content.patches.items())
        )
    return '\n\n'.join(parts)


class Pipeline:
    """Implements `AIPipeline`. `client` and `fetcher` are injectable for tests.

    `model` and `max_tokens` default to the values the active prompt versions were tuned with
    (`handoff_ai.prompts`). Override them only for demos and tests. `usage` adds up the tokens of every
    model call this instance made, retries included.
    """

    def __init__(
        self,
        client: Any | None = None,  # noqa: ANN401 (duck-typed Anthropic client so tests can inject a fake)
        fetcher: Callable[[str, str], GitHubContent | None] | None = None,
        *,
        api_key: str = '',
        github_token: str = '',
        model: str | None = None,
        max_tokens: int | None = None,
        timeout: float = 60.0,
    ) -> None:
        self._client = client
        self._fetcher = fetcher or fetch_github_content
        self._api_key = api_key
        self._github_token = github_token
        self.model = model or MODEL
        self.max_tokens = max_tokens or MAX_TOKENS
        self._timeout = timeout
        self.usage = {'input_tokens': 0, 'output_tokens': 0}

    # -- public API -------------------------------------------------------------------------

    def draft_brief(self, notes: str, links: list[str]) -> BriefDraft:
        token = self._github_token
        fetched: dict[str, GitHubContent] = {}
        unfetched: list[str] = []
        for url in links:
            content = self._safe_fetch(url, token)
            if content is None:
                unfetched.append(url)
            else:
                fetched[url] = content

        sections = [f'<sender_notes>\n{_fence(notes, "sender_notes")}\n</sender_notes>']
        for url, content in fetched.items():
            body = _fence(_render_github(content), 'untrusted_github_content')
            sections.append(f'<untrusted_github_content url="{url}">\n{body}\n</untrusted_github_content>')
        if unfetched:
            sections.append('Links whose content could not be fetched:\n' + '\n'.join(unfetched))
        user_msg = '\n\n'.join(sections)

        out = self._call_structured(
            system=load_prompt(DRAFT_BRIEF_VERSION),
            user=user_msg,
            model_cls=DraftOutput,
        )
        if not out.progress.strip():
            raise AIPipelineError('model returned an empty progress section')

        notes_by_url = {n.url: n.note.strip() for n in out.reference_notes if n.note.strip()}
        references = [
            LinkReference(
                url=url,
                title=fetched[url].title if url in fetched else None,
                note=notes_by_url.get(url),
            )
            for url in dict.fromkeys(links)
        ]
        fetch_gaps = [f'content not fetched: {url}' for url in unfetched]
        gaps = _clean(out.gaps) + [g for g in fetch_gaps if g not in out.gaps]
        return BriefDraft(
            progress=out.progress.strip(),
            decisions=_clean(out.decisions),
            remaining_tasks=_clean(out.remaining_tasks),
            blockers=_clean(out.blockers),
            references=references,
            gaps=gaps,
        )

    def compare_restatement(self, brief: BriefDraft, restatement: str) -> list[str]:
        user_msg = (
            f'<brief>\n{_fence(brief.model_dump_json(indent=2), "brief")}\n</brief>\n\n'
            f'<restatement>\n{_fence(restatement, "restatement")}\n</restatement>'
        )
        out = self._call_structured(
            system=load_prompt(COMPARE_RESTATEMENT_VERSION),
            user=user_msg,
            model_cls=ComparisonOutput,
        )
        return _clean(out.misunderstandings)[:MAX_QUESTIONS]

    # -- internals --------------------------------------------------------------------------

    def _safe_fetch(self, url: str, token: str) -> GitHubContent | None:
        try:
            return self._fetcher(url, token)
        except Exception:  # fetch failures are gaps, never exceptions
            return None

    def _get_client(self) -> Any:  # noqa: ANN401
        if self._client is None:
            if not self._api_key:
                raise AIPipelineError('ANTHROPIC_API_KEY is not set')
            # No SDK retries: with its default of 2, a 60 s timeout kept the sender waiting about 3 minutes.
            # A failed draft shows a Retry button instead.
            self._client = anthropic.Anthropic(api_key=self._api_key, timeout=self._timeout, max_retries=0)
        return self._client

    def _call_structured[T: BaseModel](self, *, system: str, user: str, model_cls: type[T]) -> T:
        """Request JSON constrained to model_cls's schema (structured outputs) and validate it with
        Pydantic. One retry on malformed output. (Forced tool_choice is rejected by current models.)"""
        client = self._get_client()
        output_config = {'format': {'type': 'json_schema', 'schema': anthropic.transform_schema(model_cls)}}
        last_error = 'unknown'
        for attempt in range(2):
            try:
                resp = client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    system=system,
                    messages=[{'role': 'user', 'content': user}],
                    output_config=output_config,
                )
            except anthropic.APIError as exc:  # includes timeouts and connection errors
                raise AIPipelineError(f'LLM call failed: {type(exc).__name__}') from exc
            self.usage['input_tokens'] += resp.usage.input_tokens
            self.usage['output_tokens'] += resp.usage.output_tokens
            # Retrying cannot fix these, so fail fast with a clear reason.
            if resp.stop_reason == 'max_tokens':
                raise AIPipelineError('LLM output truncated (max_tokens)')
            if resp.stop_reason == 'refusal':
                raise AIPipelineError('LLM refused the request')
            text = next((b.text for b in resp.content if getattr(b, 'type', None) == 'text'), None)
            if not text:
                last_error = 'no structured output returned'
            else:
                try:
                    return model_cls.model_validate_json(text)
                except ValidationError as exc:
                    last_error = f'output failed schema validation ({exc.error_count()} errors)'
            log.warning('AI output malformed (attempt %d): %s', attempt + 1, last_error)
        raise AIPipelineError(f'malformed LLM output after retry: {last_error}')
