"""The offline check that no case can pass whatever the model says (run by `just test`).

echo.yaml plays each case's good_output and bad_output back through the echo provider, with no API calls.
`python evals/echo.py <results.json>` then fails unless every good output passed and every bad output failed.
"""

import json
import sys
from pathlib import Path
from typing import Any

import yaml

CASES = Path(__file__).with_name('cases.yaml')
ERROR = 2  # promptfoo's failureReason for a row that errored; 1 is a failed assertion


def paired_cases(*_: object) -> list[dict[str, Any]]:
    """promptfoo test generator for echo.yaml: the cases that have a good and a bad output."""
    return [c for c in yaml.safe_load(CASES.read_text(encoding='utf-8')) if 'good_output' in c['vars']]


def problems(rows: list[dict[str, Any]]) -> list[str]:
    found: list[str] = []
    seen: dict[str, set[str]] = {'good': set(), 'bad': set()}
    for row in rows:
        case, side = row['testCase']['description'], row['prompt']['label']
        seen[side].add(case)
        if row['failureReason'] == ERROR:
            found.append(f'{case}: its {side} output errored: {row["error"]}')
        elif side == 'good' and not row['success']:
            found.append(f'{case} rejects its good output: {row["error"]}')
        elif side == 'bad' and row['success']:
            found.append(f'{case} accepts its bad output, so it could pass whatever the model says')
    expected = {c['description'] for c in paired_cases()}
    found += [f'{case}: no result for its {side} output' for side in seen for case in sorted(expected - seen[side])]
    return found


if __name__ == '__main__':
    rows = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))['results']['results']
    if found := problems(rows):
        print('\n'.join(found))
        sys.exit(1)
    print(f'echo check: {len(rows) // 2} cases accept their good output and reject their bad output')
