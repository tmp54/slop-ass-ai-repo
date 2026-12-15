"""List the study measures the app records for each handoff: time from approval to restatement, and questions.

Run from the repository root:  python3 docs/study/app_times.py backend/handoff.db

It opens the SQLite file read-only. The baseline condition is not in the app: take its time from the issue and
comment timestamps or a stopwatch. Questions asked off the platform are not in the database either, so the
observer's count in results.csv is the one to use; the number here is only a cross-check.
"""

import sqlite3
import sys
from datetime import datetime
from pathlib import Path


def parse(value: str) -> datetime:
    return datetime.fromisoformat(value)


def main(db: Path) -> int:
    if not db.exists():
        sys.exit(f'No database at {db}')
    con = sqlite3.connect(f'{db.resolve().as_uri()}?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    handoffs = con.execute('SELECT id, title, state FROM handoffs ORDER BY id').fetchall()
    print(f'{"Handoff":<9}{"State":<20}{"Approve to restate":<20}{"Questions in app":<18}Title')
    for h in handoffs:
        events = con.execute(
            'SELECT event, created_at FROM transitions WHERE handoff_id = ? ORDER BY id', (h['id'],)
        ).fetchall()
        approved = next((parse(e['created_at']) for e in events if e['event'] == 'approve'), None)
        restated = next(
            (
                parse(e['created_at'])
                for e in events
                if e['event'] == 'restate' and approved and parse(e['created_at']) >= approved
            ),
            None,
        )
        seconds = f'{(restated - approved).total_seconds():.0f} s' if approved and restated else '-'
        questions = con.execute('SELECT COUNT(*) FROM questions WHERE handoff_id = ?', (h['id'],)).fetchone()[0]
        print(f'#{h["id"]:<8}{h["state"]:<20}{seconds:<20}{questions:<18}{h["title"]}')
    return 0


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python3 docs/study/app_times.py path/to/handoff.db')
    sys.exit(main(Path(sys.argv[1])))
