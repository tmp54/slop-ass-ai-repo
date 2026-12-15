"""Summarise docs/study/results.csv: the per-pair table and the pre-set targets.

Run from the repository root:  python3 docs/study/analyze.py [path/to/results.csv]

Targets (docs/study/README.md): on average at least one more correctly restated fact with the tool, at least 30%
fewer clarification questions, and no worse task completion. Every pair is printed, including pairs where the tool
did worse. Rows with condition `tool_manual` (the AI value check) are listed separately and not used for the targets.
"""

import csv
import sys
from dataclasses import dataclass
from pathlib import Path

FACT_TARGET = 1.0
QUESTION_TARGET = 0.30


@dataclass
class Handoff:
    facts: int
    seconds: int | None
    questions: int
    completed: bool
    confidence: int | None


def _int_or_none(value: str) -> int | None:
    value = value.strip()
    return int(value) if value else None


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def to_handoff(row: dict[str, str]) -> Handoff:
    return Handoff(
        facts=int(row['facts_correct']),
        seconds=_int_or_none(row['time_seconds']),
        questions=int(row['questions']),
        completed=row['completed_without_help'].strip().lower() == 'yes',
        confidence=_int_or_none(row['confidence']),
    )


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def fmt(value: float | None, digits: int = 2) -> str:
    return '-' if value is None else f'{value:.{digits}f}'


def main(path: Path) -> int:
    rows = read_rows(path)
    if not rows:
        print(f'{path} has no rows yet: nothing to summarise.')
        return 0

    pairs: dict[str, dict[str, Handoff]] = {}
    manual: list[dict[str, str]] = []
    for row in rows:
        condition = row['condition'].strip()
        if condition == 'tool_manual':
            manual.append(row)
            continue
        if condition not in ('tool', 'baseline'):
            sys.exit(f'pair {row["pair"]}: condition must be tool, baseline or tool_manual, got {condition!r}')
        pairs.setdefault(row['pair'].strip(), {})[condition] = to_handoff(row)

    complete = {p: v for p, v in pairs.items() if 'tool' in v and 'baseline' in v}
    for p, v in pairs.items():
        if p not in complete:
            print(f'Pair {p}: only {", ".join(v)} recorded, left out of the comparison.')

    print(f'{"Pair":<6}{"Facts b/t":<12}{"Time s b/t":<16}{"Questions b/t":<16}{"Completed b/t":<16}{"Tool worse on"}')
    fact_diffs: list[float] = []
    question_cuts: list[float] = []
    time_diffs: list[float] = []
    completed_base = completed_tool = 0
    for p, v in sorted(complete.items()):
        b, t = v['baseline'], v['tool']
        worse = []
        if t.facts < b.facts:
            worse.append('facts')
        if t.seconds is not None and b.seconds is not None and t.seconds > b.seconds:
            worse.append('time')
        if t.questions > b.questions:
            worse.append('questions')
        if b.completed and not t.completed:
            worse.append('completion')
        fact_diffs.append(t.facts - b.facts)
        if t.seconds is not None and b.seconds is not None:
            time_diffs.append(t.seconds - b.seconds)
        if b.questions > 0:
            question_cuts.append((b.questions - t.questions) / b.questions)
        completed_base += b.completed
        completed_tool += t.completed
        secs = f'{b.seconds if b.seconds is not None else "-"}/{t.seconds if t.seconds is not None else "-"}'
        print(
            f'{p:<6}{f"{b.facts}/{t.facts}":<12}{secs:<16}{f"{b.questions}/{t.questions}":<16}'
            f'{f"{b.completed}/{t.completed}".replace("True", "y").replace("False", "n"):<16}{", ".join(worse) or "-"}'
        )

    n = len(complete)
    print(f'\nComplete pairs: {n}')
    if n == 0:
        return 0
    mean_facts = mean(fact_diffs)
    mean_cut = mean(question_cuts)
    print(f'Mean facts, tool minus baseline: {fmt(mean_facts)}   (target: at least {FACT_TARGET:g} more)')
    skipped = n - len(question_cuts)
    print(
        f'Mean question reduction: {fmt(None if mean_cut is None else mean_cut * 100, 0)}%   '
        f'(target: at least {QUESTION_TARGET * 100:.0f}%; {skipped} pair(s) with zero baseline questions left out)'
    )
    print(
        f'Mean time difference, tool minus baseline: {fmt(mean(time_diffs), 0)} s (negative means the tool was faster)'
    )
    print(f'Completed without help: baseline {completed_base} of {n}, tool {completed_tool} of {n}')

    facts_ok = mean_facts is not None and mean_facts >= FACT_TARGET
    questions_ok = mean_cut is not None and mean_cut >= QUESTION_TARGET
    completion_ok = completed_tool >= completed_base
    print(f'\nFact target met: {facts_ok}\nQuestion target met: {questions_ok}\nCompletion not worse: {completion_ok}')
    if n < 6:
        print(
            f'\nOnly {n} complete pair(s): this shows direction and usability problems, not a result for a population.'
        )

    if manual:
        print('\nAI value check (tool_manual), not part of the targets:')
        for row in manual:
            print(
                f'  pair {row["pair"]}: facts {row["facts_correct"]}, questions {row["questions"]}, task {row["task"]}'
            )
    return 0


if __name__ == '__main__':
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('results.csv')))
