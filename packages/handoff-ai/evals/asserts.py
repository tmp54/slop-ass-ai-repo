"""promptfoo Python assertions for the checks that have no built-in: item counts, the share of CJK letters and
reference notes.

Use them as `type: python`, `value: file://asserts.py:<name>`, with the field (a name from fields.py) and the
limit in the assertion's `config`.
"""

import json
import re
from typing import Any

from fields import items

_CJK = re.compile(r'[㐀-䶿一-鿿぀-ヿ가-힯]')
_LATIN = re.compile(r'[A-Za-z]')


def _result(failure: str | None) -> dict[str, Any]:
    return {'pass': failure is None, 'score': 0.0 if failure else 1.0, 'reason': failure or 'Assertion passed'}


def min_items(output: Any, context: dict[str, Any]) -> dict[str, Any]:  # noqa: ANN401
    c = context['config']
    n = len(items(output, c['field']))
    return _result(None if n >= c['n'] else f'{c["field"]} has {n} items (min {c["n"]})')


def max_items(output: Any, context: dict[str, Any]) -> dict[str, Any]:  # noqa: ANN401
    c = context['config']
    n = len(items(output, c['field']))
    return _result(None if n <= c['n'] else f'{c["field"]} has {n} items (max {c["n"]})')


def max_matches(output: Any, context: dict[str, Any]) -> dict[str, Any]:  # noqa: ANN401
    """At most `n` items of the field mention any of `terms` (case-insensitive)."""
    c = context['config']
    terms = [t.lower() for t in c['terms']]
    n = sum(any(t in item.lower() for t in terms) for item in items(output, c['field']))
    return _result(None if n <= c['n'] else f'{n} items in {c["field"]} mention {c["terms"]} (max {c["n"]})')


def cjk_ratio_min(output: Any, context: dict[str, Any]) -> dict[str, Any]:  # noqa: ANN401
    """At least `min` of the field's letters are Chinese, Japanese or Korean, so the reply kept the notes' language."""
    c = context['config']
    text = ' '.join(items(output, c['field']))
    cjk, latin = len(_CJK.findall(text)), len(_LATIN.findall(text))
    if cjk + latin == 0:
        return _result(f'{c["field"]} has no letters to measure')
    ratio = cjk / (cjk + latin)
    return _result(None if ratio >= c['min'] else f'CJK ratio in {c["field"]} is {ratio:.2f} (min {c["min"]})')


def references_have_notes(output: Any, context: dict[str, Any]) -> dict[str, Any]:  # noqa: ANN401
    """Every entry of the field (`references`) has a note. The pipeline drops a note whose URL the model changed."""
    result = json.loads(output) if isinstance(output, str) else output
    missing = [r['url'] for r in result.get(context['config']['field'], []) if not r.get('note')]
    return _result(f'references without a note: {missing}' if missing else None)
