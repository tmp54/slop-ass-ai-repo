"""List the study measures the app records for each handoff.

Run from the repository root:  python3 docs/study/app_times.py backend/handoff.db

For each handoff it prints three times from the app's own transition timestamps:

- AI wait: from the sender submitting the notes to the AI draft appearing (part of the sender's preparation).
- Sender review: from the AI draft appearing to the sender approving it (the sender's review).
- Receiver time: from the sender's approval to the receiver's first restatement.

The app does not see the time the sender spends before submitting (reading the task notes and pasting them in), so
add the stopwatch time from the facilitator's "go" to the submit to the AI wait to get the sender's preparation time
for `results.csv`. The baseline condition is not in the app: take its times from the issue and comment timestamps or
a stopwatch. Questions asked off the platform are not in the database either, so the observer's count in
results.csv is the one to use; the number here is only a cross-check.

The database is opened read-only.
"""

import sqlite3
import sys
from datetime import datetime
from pathlib import Path


def parse(value: str) -> datetime:
    return datetime.fromisoformat(value)


def first_at(events: list[sqlite3.Row], name: str, not_before: datetime | None = None) -> datetime | None:
    for e in events:
        at = parse(e['created_at'])
        if e['event'] == name and (not_before is None or at >= not_before):
            return at
    return None


def seconds(start: datetime | None, end: datetime | None) -> str:
    return f'{(end - start).total_seconds():.0f} s' if start and end else '-'


def main(db: Path) -> int:
    if not db.exists():
        sys.exit(f'No database at {db}')
    con = sqlite3.connect(f'{db.resolve().as_uri()}?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    handoffs = con.execute('SELECT id, title, state FROM handoffs ORDER BY id').fetchall()
    print(
        f'{"Handoff":<9}{"State":<20}{"AI wait":<10}{"Sender review":<15}{"Receiver time":<15}'
        f'{"Questions in app":<18}Title'
    )
    for h in handoffs:
        events = con.execute(
            'SELECT event, created_at FROM transitions WHERE handoff_id = ? ORDER BY id', (h['id'],)
        ).fetchall()
        submitted = first_at(events, 'submit')
        drafted = first_at(events, 'draft', submitted)
        approved = first_at(events, 'approve', drafted)
        restated = first_at(events, 'restate', approved)
        questions = con.execute('SELECT COUNT(*) FROM questions WHERE handoff_id = ?', (h['id'],)).fetchone()[0]
        print(
            f'#{h["id"]:<8}{h["state"]:<20}{seconds(submitted, drafted):<10}{seconds(drafted, approved):<15}'
            f'{seconds(approved, restated):<15}{questions:<18}{h["title"]}'
        )
    return 0


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python3 docs/study/app_times.py path/to/handoff.db')
    sys.exit(main(Path(sys.argv[1])))
