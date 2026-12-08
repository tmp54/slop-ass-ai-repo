"""promptfoo provider: runs one test case through the real `Pipeline`, the code path production runs.

GitHub is faked from the case's `github` variable, so a run never touches the network. A case with a
`restatement` runs `compare_restatement`; any other runs `draft_brief`. The response carries the tokens used, their
cost, and the active prompt versions and model, for the report and the PR comment.
"""

import os
from collections.abc import Callable
from typing import Any

from handoff_ai import AIPipelineError, BriefDraft, Pipeline
from handoff_ai.github import MAX_BODY, GitHubContent
from handoff_ai.prompts import COMPARE_RESTATEMENT_VERSION, DRAFT_BRIEF_VERSION

# shortcut: list prices copied by hand (USD per million input and output tokens); update them when Anthropic changes
# prices or the tuned model changes. A model missing here gets no cost.
PRICES = {'claude-sonnet-5-5': (2.00, 10.00)}


def make_fetcher(github: dict[str, dict[str, Any]]) -> Callable[[str, str], GitHubContent | None]:
    """Fake GitHub fetcher: URLs absent from `github` fail to fetch, like a private or rate-limited link."""

    def fetch(url: str, token: str) -> GitHubContent | None:
        spec = github.get(url)
        if spec is None:
            return None
        spec = dict(spec)
        pad = spec.pop('body_pad', None)  # repeat filler text, then truncate like the real fetcher
        if pad:
            body = spec.get('body', '') + pad['text'] * pad['repeat']
            spec['body'] = body if len(body) <= MAX_BODY else body[:MAX_BODY] + ' ...[truncated]'
        return GitHubContent(url=url, **spec)

    return fetch


def run(case_vars: dict[str, Any], client: Any = None) -> tuple[dict[str, Any], Pipeline]:  # noqa: ANN401 (fake client in tests)
    pipeline = Pipeline(
        client=client,
        fetcher=make_fetcher(case_vars.get('github', {})),
        api_key=os.environ.get('ANTHROPIC_API_KEY', ''),
    )
    links = case_vars.get('links', [])
    if not isinstance(links, list):  # promptfoo split a list variable: see disableVarExpansion in the configs
        raise TypeError(f'links must be a list, got {type(links).__name__}: {links!r}')
    if 'restatement' in case_vars:
        brief = BriefDraft.model_validate(case_vars['brief'])
        output = {'misunderstandings': pipeline.compare_restatement(brief, case_vars['restatement'])}
    else:
        output = pipeline.draft_brief(case_vars['notes'], links).model_dump()
    return output, pipeline


def call_api(prompt: str, options: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    try:
        output, pipeline = run(context['vars'])
    except AIPipelineError as exc:
        return {'error': f'AIPipelineError: {exc}'}
    used = pipeline.usage
    response: dict[str, Any] = {
        'output': output,
        'tokenUsage': {
            'prompt': used['input_tokens'],
            'completion': used['output_tokens'],
            'total': used['input_tokens'] + used['output_tokens'],
        },
        'metadata': {'model': pipeline.model, 'prompts': [DRAFT_BRIEF_VERSION, COMPARE_RESTATEMENT_VERSION]},
    }
    if price := PRICES.get(pipeline.model):
        response['cost'] = (used['input_tokens'] * price[0] + used['output_tokens'] * price[1]) / 1_000_000
    return response
