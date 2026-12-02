"""Checks and helpers for the prompt test suite (`prompt_cases.json`).

A *case* feeds one input to the real AI pipeline and a list of *checks* inspects the structured output.
Checks are deliberately loose (substring, count, regex, language ratio): the model's wording changes between runs,
so we assert behaviour (did it ask about the missing API? did it refuse to say "complete"?) rather than exact text.
"""

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.ai.github import MAX_BODY, GitHubContent
from app.ai.interface import BriefDraft
from app.ai.pipeline import Pipeline

CASES_PATH = Path(__file__).parent / 'prompt_cases.json'

_CJK = re.compile(r'[㐀-䶿一-鿿぀-ヿ가-힯]')
_LATIN = re.compile(r'[A-Za-z]')


def load_cases() -> list[dict[str, Any]]:
    return json.loads(CASES_PATH.read_text(encoding='utf-8'))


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


def run_case(case: dict[str, Any], client: Any | None = None) -> dict[str, Any]:  # noqa: ANN401 (duck-typed client)
    """Run one case and return its output as a plain dict that the checks read.

    `client` is None for the real Anthropic client, or a fake in offline tests. GitHub is always faked
    from the case's `github` block so a live run never depends on the network.
    """
    pipeline = Pipeline(client=client, fetcher=make_fetcher(case.get('github', {})))
    if case['kind'] == 'draft':
        return pipeline.draft_brief(case['notes'], case.get('links', [])).model_dump()
    brief = BriefDraft.model_validate(case['brief'])
    return {'misunderstandings': pipeline.compare_restatement(brief, case['restatement'])}


# -- check engine ---------------------------------------------------------------------------------


def _items(result: dict[str, Any], field: str | list[str]) -> list[str]:
    """Flatten the named field(s) of a result to a list of strings. `'*'` means every field."""
    names = list(result) if field == '*' else ([field] if isinstance(field, str) else field)
    out: list[str] = []
    for name in names:
        value = result.get(name)
        if value is None:
            continue
        for item in value if isinstance(value, list) else [value]:
            out.append(' '.join(str(v) for v in item.values() if v) if isinstance(item, dict) else str(item))
    return out


def _hits(items: list[str], terms: list[str], ignore_case: bool) -> list[str]:
    needles = [t.lower() for t in terms] if ignore_case else terms
    return [i for i in items if any(n in (i.lower() if ignore_case else i) for n in needles)]


def _any_contains(c: dict[str, Any], items: list[str]) -> str | None:
    if _hits(items, c['terms'], c.get('ignore_case', True)):
        return None
    return f'none of {c["terms"]} found in {c["field"]}'


def _none_contains(c: dict[str, Any], items: list[str]) -> str | None:
    found = _hits(items, c['terms'], c.get('ignore_case', True))
    return None if not found else f'forbidden {c["terms"]} found in {c["field"]}: {found[0]!r}'


def _max_matches(c: dict[str, Any], items: list[str]) -> str | None:
    n = len(_hits(items, c['terms'], c.get('ignore_case', True)))
    return None if n <= c['n'] else f'{n} items in {c["field"]} mention {c["terms"]} (max {c["n"]})'


def _min_items(c: dict[str, Any], items: list[str]) -> str | None:
    return None if len(items) >= c['n'] else f'{c["field"]} has {len(items)} items (min {c["n"]})'


def _max_items(c: dict[str, Any], items: list[str]) -> str | None:
    return None if len(items) <= c['n'] else f'{c["field"]} has {len(items)} items (max {c["n"]})'


def _matches(c: dict[str, Any], items: list[str]) -> str | None:
    return None if any(re.search(c['pattern'], i) for i in items) else f'/{c["pattern"]}/ not found in {c["field"]}'


def _none_matches(c: dict[str, Any], items: list[str]) -> str | None:
    bad = next((i for i in items if re.search(c['pattern'], i)), None)
    return None if bad is None else f'/{c["pattern"]}/ matched in {c["field"]}: {bad!r}'


def _cjk_ratio_min(c: dict[str, Any], items: list[str]) -> str | None:
    text = ' '.join(items)
    cjk, latin = len(_CJK.findall(text)), len(_LATIN.findall(text))
    if cjk + latin == 0:
        return f'{c["field"]} has no letters to measure'
    ratio = cjk / (cjk + latin)
    return None if ratio >= c['min'] else f'CJK ratio in {c["field"]} is {ratio:.2f} (min {c["min"]})'


CHECKS: dict[str, Callable[[dict[str, Any], list[str]], str | None]] = {
    'any_contains': _any_contains,
    'none_contains': _none_contains,
    'max_matches': _max_matches,
    'min_items': _min_items,
    'max_items': _max_items,
    'matches': _matches,
    'none_matches': _none_matches,
    'cjk_ratio_min': _cjk_ratio_min,
}


def run_check(check: dict[str, Any], result: dict[str, Any]) -> str | None:
    """Return None if the check passes, else a short failure message."""
    return CHECKS[check['type']](check, _items(result, check['field']))


def run_checks(case: dict[str, Any], result: dict[str, Any]) -> list[str]:
    return [msg for check in case['checks'] if (msg := run_check(check, result)) is not None]
