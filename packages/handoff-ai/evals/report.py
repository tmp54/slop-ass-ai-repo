"""Read promptfoo's results.json for CI.

python evals/report.py errors results.json
    Exit 1 if any row errored (the provider raised, or promptfoo could not run an assertion). Failed
    assertions alone exit 0: they are reported, not blocking.
python evals/report.py comment --pr pr.json [--main main.json] [--sha SHA] [--run-url URL]
    Print the Markdown for the PR comment, or a manual run's job summary when --main is left out.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ERROR = 2  # promptfoo's failureReason for a row that errored; 1 is a failed assertion


def load(path: str | None) -> list[dict[str, Any]] | None:
    if path is None or not Path(path).exists():
        return None
    return json.loads(Path(path).read_text(encoding='utf-8'))['results']['results']


def first_line(text: str) -> str:
    return text.strip().splitlines()[0][:300] if text.strip() else '(no message)'


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Per case: runs passed and run count, and how often each failed assertion's reason occurred."""
    runs: dict[str, list[int]] = {}
    reasons: dict[str, Counter[str]] = {}
    errors: Counter[str] = Counter()
    meta: dict[str, Any] = {}
    for row in rows:
        case = row['testCase']['description']
        passed, total = runs.get(case, [0, 0])
        runs[case] = [passed + bool(row['success']), total + 1]
        if row['failureReason'] == ERROR:
            errors[f'{case}: {first_line(row["error"])}'] += 1
        elif not row['success']:
            failed = [c['reason'] for c in row['gradingResult']['componentResults'] if not c['pass']]
            reasons.setdefault(case, Counter()).update(failed)
        meta = meta or (row.get('response') or {}).get('metadata') or {}
    return {
        'runs': runs,
        'reasons': reasons,
        'errors': errors,
        'meta': meta,
        'tokens': sum(row['tokenUsage'].get('total', 0) for row in rows),
        'cost': sum(row.get('cost') or 0 for row in rows),
    }


def _cell(s: dict[str, Any] | None, case: str) -> str:
    if s is None or case not in s['runs']:
        return '-'
    passed, total = s['runs'][case]
    return f'{passed}/{total}' + ('' if passed == total else ' ⚠️')


def _overview(s: dict[str, Any] | None, missing: str) -> list[str]:
    if s is None:
        return [missing] * 5
    passed = sum(p for p, _ in s['runs'].values())
    total = sum(t for _, t in s['runs'].values())
    return [
        ', '.join(s['meta'].get('prompts', [])) or 'unknown',
        s['meta'].get('model', 'unknown'),
        f'{passed} / {total}',
        f'{s["tokens"]:,}',
        f'${s["cost"]:.2f}' if s['cost'] else 'unknown',
    ]


def _failures(title: str, s: dict[str, Any]) -> list[str]:
    lines = []
    for case, counter in s['reasons'].items():
        for reason, n in counter.most_common():
            lines.append(f'- **{case}** ({n} of {s["runs"][case][1]} runs): {reason}')
    lines += [f'- {error} ({n} runs)' for error, n in s['errors'].items()]
    return [f'### {title}', '', *lines, ''] if lines else []


def comment(
    pr: list[dict[str, Any]], main: list[dict[str, Any]] | None, run_url: str | None, sha: str | None = None
) -> str:
    p = summarize(pr)
    m = summarize(main) if main is not None else None
    sides = ['`main`', 'this PR'] if main is not None else ['this run']
    columns = [m, p] if main is not None else [p]
    out = ['<!-- handoff-ai eval -->', '## Prompt eval', '']
    if sha:
        out += [f'Evaluated commit `{sha[:7]}`.', '']
    if main is None:
        out += [
            'Only one side was evaluated: a manual run, `main` has no handoff-ai package yet, or its eval failed to '
            'run (see the workflow run).',
            '',
        ]
    elif m is not None and m['errors']:
        out += [
            f'`main` is not fully comparable: {sum(m["errors"].values())} runs errored, probably because this PR '
            'changes something the eval depends on. Its errors are listed below.',
            '',
        ]
    labels = ['Prompt versions', 'Model', 'Runs passed', 'Tokens', 'Cost']
    rows = list(zip(labels, *[_overview(s, '-') for s in columns], strict=True))
    out += ['| | ' + ' | '.join(sides) + ' |', '|---|' + '---|' * len(sides)]
    out += ['| ' + ' | '.join(r) + ' |' for r in rows]
    out += ['', '| Case | ' + ' | '.join(sides) + ' |', '|---|' + '---|' * len(sides)]
    cases = list(dict.fromkeys([*p['runs'], *(m['runs'] if m else [])]))
    out += [f'| {case} | ' + ' | '.join(_cell(s, case) for s in columns) + ' |' for case in cases]
    out.append('')
    out += _failures('Failed on this PR' if main is not None else 'Failed', p)
    if m is not None:
        out += _failures('Failed on `main`', m)
    where = f'[this workflow run]({run_url})' if run_url else 'the workflow run'
    out.append(
        f'Each case ran {max(t for _, t in p["runs"].values()) if p["runs"] else 0} times. Raw outputs and the HTML '
        f'report are in the artifacts of {where}. Failing cases are reported, not blocking (D-025).'
    )
    out += [
        '',
        'On a PR the eval runs when the PR is marked ready for review, not on pushes. To evaluate newer commits, '
        'convert the PR to draft and mark it ready again.',
    ]
    return '\n'.join(out) + '\n'


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    errors = sub.add_parser('errors')
    errors.add_argument('results')
    report = sub.add_parser('comment')
    report.add_argument('--pr', required=True)
    report.add_argument('--main')
    report.add_argument('--sha')
    report.add_argument('--run-url')
    args = parser.parse_args()

    if args.command == 'errors':
        rows = load(args.results)
        if rows is None:
            print(f'{args.results} not found: the eval did not run')
            return 1
        found = summarize(rows)['errors']
        for error, n in found.items():
            print(f'{error} ({n} runs)')
        return 1 if found else 0

    pr = load(args.pr)
    if pr is None:
        print('## Prompt eval\n\nThe eval of this PR produced no results; see the workflow run.')
        return 0
    print(comment(pr, load(args.main), args.run_url, args.sha), end='')
    return 0


if __name__ == '__main__':
    sys.exit(main())
