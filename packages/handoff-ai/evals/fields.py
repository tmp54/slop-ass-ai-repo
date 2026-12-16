"""promptfoo transforms that pick one field of the model's output for a built-in assertion.

Each joins the field's items one per line, so an assertion sees only that field and a regex's `.` can't run from
one item into the next. Use them as `transform: file://fields.py:<name>`.
"""

import json
from collections.abc import Callable
from typing import Any

STATEMENTS = ['progress', 'decisions', 'remaining_tasks', 'blockers']  # what a brief states as fact
# Gaps the pipeline adds itself (pipeline.py), which `model_gaps` leaves out; test_evals.py checks they still match
CODE_GAPS = ('content not fetched: ', 'Hidden characters were removed from ')


def items(output: Any, field: str) -> list[str]:  # noqa: ANN401 (an object from the live provider, JSON text from echo)
    """The items of `field` as strings. `statements` means the fields in STATEMENTS, `model_gaps` the gaps the model
    wrote (without CODE_GAPS), and `model_text` everything the model wrote: every field, but only the notes of
    `references` (the pipeline copies their URLs and titles) and only `model_gaps`."""
    if field == 'model_gaps':
        return [g for g in items(output, 'gaps') if not g.startswith(CODE_GAPS)]
    result = json.loads(output) if isinstance(output, str) else output
    if field == 'model_text':
        notes: list[str] = [r['note'] for r in result.get('references') or [] if r.get('note')]
        rest = [i for name in result if name not in ('references', 'gaps') for i in items(result, name)]
        return rest + notes + items(result, 'model_gaps')
    names = STATEMENTS if field == 'statements' else [field]
    out: list[str] = []
    for name in names:
        value = result.get(name)
        if value is None:
            continue
        for item in value if isinstance(value, list) else [value]:
            out.append(' '.join(str(v) for v in item.values() if v) if isinstance(item, dict) else str(item))
    return out


def _joined(field: str) -> Callable[[Any, object], str]:
    def transform(output: Any, context: object) -> str:  # noqa: ANN401
        return '\n'.join(items(output, field))

    return transform


progress = _joined('progress')
decisions = _joined('decisions')
remaining_tasks = _joined('remaining_tasks')
blockers = _joined('blockers')
references = _joined('references')
gaps = _joined('gaps')
model_gaps = _joined('model_gaps')
misunderstandings = _joined('misunderstandings')
statements = _joined('statements')
model_text = _joined('model_text')
