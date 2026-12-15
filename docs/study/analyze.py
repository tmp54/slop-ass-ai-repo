"""Summarise docs/study/results.csv: the per-pair table and the pre-set targets.

Run from the repository root:  python3 docs/study/analyze.py [path/to/results.csv]

Targets (docs/study/README.md): on average at least one more correctly restated fact with the tool, at least 30%
fewer clarification questions, and no worse task completion. Every pair is printed, including pairs where the tool
did worse. The sender's preparation and review time are reported next to the receiver's time, because the receiver's
timer starts only after the sender has finished. Rows with condition `tool_manual` (the AI value check) are
summarised separately and not used for the targets.
"""

import csv
import sys
from dataclasses import dataclass
from pathlib import Path

FACT_TARGET = 1.0
QUESTION_TARGET = 0.30


@dataclass
class Handoff:
    task: str
    facts: int
    seconds: int | None
    prep: int | None
    review: int | None
    questions: int
    completed: bool
    confidence: int | None

    @property
    def sender_total(self) -> int | None:
        return None if self.prep is None or self.review is None else self.prep + self.review


def _int_or_none(value: str) -> int | None:
    value = value.strip()
    return int(value) if value else None


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def to_handoff(row: dict[str, str]) -> Handoff:
    return Handoff(
        task=row['task'].strip(),
        facts=int(row['facts_correct']),
        seconds=_int_or_none(row['time_seconds']),
        prep=_int_or_none(row['sender_prep_seconds']),
        review=_int_or_none(row['sender_review_seconds']),
        questions=int(row['questions']),
        completed=row['completed_without_help'].strip().lower() == 'yes',
        confidence=_int_or_none(row['confidence']),
    )


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def fmt(value: float | None, digits: int = 2) -> str:
    return '-' if value is None else f'{value:.{digits}f}'


def pair_text(b: int | None, t: int | None) -> str:
    return f'{"-" if b is None else b}/{"-" if t is None else t}'


def main(path: Path) -> int:
    rows = read_rows(path)
    if not rows:
        print(f'{path} has no rows yet: nothing to summarise.')
        return 0

    pairs: dict[str, dict[str, Handoff]] = {}
    manual: list[tuple[str, Handoff]] = []
    for row in rows:
        condition = row['condition'].strip()
        handoff = to_handoff(row)
        if condition == 'tool_manual':
            manual.append((row['pair'].strip(), handoff))
            continue
        if condition not in ('tool', 'baseline'):
            sys.exit(f'pair {row["pair"]}: condition must be tool, baseline or tool_manual, got {condition!r}')
        pairs.setdefault(row['pair'].strip(), {})[condition] = handoff

    complete = {p: v for p, v in pairs.items() if 'tool' in v and 'baseline' in v}
    for p, v in pairs.items():
        if p not in complete:
            print(f'Pair {p}: only {", ".join(v)} recorded, left out of the comparison.')

    header = (
        f'{"Pair":<6}{"Facts b/t":<11}{"Recv s b/t":<14}{"Prep s b/t":<14}{"Review s b/t":<15}'
        f'{"Questions b/t":<15}{"Completed b/t":<15}Tool worse on'
    )
    print(header)
    fact_diffs: list[float] = []
    question_cuts: list[float] = []
    time_diffs: list[float] = []
    prep_diffs: list[float] = []
    review_diffs: list[float] = []
    sender_diffs: list[float] = []
    completed_base = completed_tool = 0
    for p, v in sorted(complete.items()):
        b, t = v['baseline'], v['tool']
        worse = []
        if t.facts < b.facts:
            worse.append('facts')
        if t.seconds is not None and b.seconds is not None and t.seconds > b.seconds:
            worse.append('receiver time')
        if t.sender_total is not None and b.sender_total is not None and t.sender_total > b.sender_total:
            worse.append('sender time')
        if t.questions > b.questions:
            worse.append('questions')
        if b.completed and not t.completed:
            worse.append('completion')
        fact_diffs.append(t.facts - b.facts)
        if t.seconds is not None and b.seconds is not None:
            time_diffs.append(t.seconds - b.seconds)
        if t.prep is not None and b.prep is not None:
            prep_diffs.append(t.prep - b.prep)
        if t.review is not None and b.review is not None:
            review_diffs.append(t.review - b.review)
        if t.sender_total is not None and b.sender_total is not None:
            sender_diffs.append(t.sender_total - b.sender_total)
        if b.questions > 0:
            question_cuts.append((b.questions - t.questions) / b.questions)
        completed_base += b.completed
        completed_tool += t.completed
        done = f'{"y" if b.completed else "n"}/{"y" if t.completed else "n"}'
        print(
            f'{p:<6}{f"{b.facts}/{t.facts}":<11}{pair_text(b.seconds, t.seconds):<14}'
            f'{pair_text(b.prep, t.prep):<14}{pair_text(b.review, t.review):<15}'
            f'{f"{b.questions}/{t.questions}":<15}{done:<15}{", ".join(worse) or "-"}'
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
    print('Time differences, tool minus baseline (negative means the tool was faster):')
    print(f'  receiver, release to first restatement: {fmt(mean(time_diffs), 0)} s  ({len(time_diffs)} pair(s))')
    print(f'  sender preparation:                     {fmt(mean(prep_diffs), 0)} s  ({len(prep_diffs)} pair(s))')
    print(f'  sender review:                          {fmt(mean(review_diffs), 0)} s  ({len(review_diffs)} pair(s))')
    print(f'  sender preparation plus review:         {fmt(mean(sender_diffs), 0)} s  ({len(sender_diffs)} pair(s))')
    print(f'Completed without help: baseline {completed_base} of {n}, tool {completed_tool} of {n}')

    facts_ok = mean_facts is not None and mean_facts >= FACT_TARGET
    questions_ok = mean_cut is not None and mean_cut >= QUESTION_TARGET
    completion_ok = completed_tool >= completed_base
    print(f'\nFact target met: {facts_ok}\nQuestion target met: {questions_ok}\nCompletion not worse: {completion_ok}')
    if n < 6:
        print(
            f'\nOnly {n} complete pair(s): this shows direction and usability problems, not a result for a population.'
        )

    print(
        '\nThe comparison above is of the whole workflow (structure, AI drafting and the restatement check '
        'together). It does not show how much of a difference comes from the AI drafting.'
    )
    if manual:
        print(
            '\nAI value check (tool_manual), not part of the targets. '
            'Compared with the AI-draft handoffs on the same task:'
        )
        for p, m in manual:
            ai = [v['tool'] for v in pairs.values() if 'tool' in v and v['tool'].task == m.task]
            print(
                f'  pair {p}, task {m.task}, manual brief: facts {m.facts}, sender prep {fmt(m.prep, 0)} s, '
                f'review {fmt(m.review, 0)} s, questions {m.questions}'
            )
            print(
                f'    AI draft, same task ({len(ai)} handoff(s)): mean facts {fmt(mean([h.facts for h in ai]))}, '
                f'mean prep {fmt(mean([h.prep for h in ai if h.prep is not None]), 0)} s, '
                f'mean review {fmt(mean([h.review for h in ai if h.review is not None]), 0)} s'
            )
    else:
        print('\nAI value check: no tool_manual rows, so the AI-specific benefit was not tested.')
    return 0


if __name__ == '__main__':
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('results.csv')))
