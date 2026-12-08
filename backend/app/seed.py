"""Load demo handoffs into the database: `uv run python -m app.seed` (see docs/demo.md).

Every step goes through `services`, so the demo rows carry real audit transitions and timestamps. The
AI is a canned offline pipeline (`DemoPipeline`), so seeding never calls Anthropic or GitHub, whatever
`AI_PIPELINE` says in `.env`. Two demo accounts (`alice`, the sender, and `bob`, the receiver) are created first.
The three handoffs sit in different states for the demo:

- `ai_drafted`: the sender still has to review the brief.
- `sender_approved`: the receiver can read the brief and has one unanswered question.
- `completed`: the whole flow was done, including a question and an answer.
"""

import argparse
import os
import sys
from collections.abc import Generator, Sequence
from contextlib import contextmanager

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import auth, services
from app.ai.interface import get_pipeline
from app.config import get_settings
from app.db import SessionLocal
from app.models import Handoff, User
from app.schemas import HandoffCreate
from app.state_machine import Actor
from handoff_ai import BriefDraft, LinkReference

# Demo accounts: alice hands work over to bob in every demo handoff. Fixed and public on purpose: this is
# sample data for a local demo, never a place for a real password.
DEMO_SENDER = 'alice'
DEMO_RECEIVER = 'bob'
DEMO_PASSWORD = 'demo-password'

REPORTS_NOTES = (
    'Progress:\n'
    'We are moving the nightly report job from cron to a queue worker. The worker reads jobs and writes the '
    'CSV output. It already runs on staging for the "daily-sales" report and the output matches the old job.\n\n'
    'Decisions:\n'
    'We use the existing Redis instance instead of adding a new broker, because ops does not want another '
    'service to run. Retries are capped at 3 so a bad report cannot loop forever.\n\n'
    'What is left:\n'
    'Port the "weekly-inventory" and "monthly-finance" reports. Remove the old cron entries after both run '
    'on the worker for a week.\n\n'
    'Blockers:\n'
    'The finance report needs read access to the ledger database, and we do not have credentials yet. We '
    'have not decided how failed jobs should alert someone.'
)
SEARCH_NOTES = (
    'The public search endpoint got hammered last week, so I started adding rate limiting. A token bucket '
    'per API key is in (PR 118). Anonymous traffic is not limited yet. I picked 60 requests a minute from '
    "last month's logs, but nobody has agreed it is the right number. Still to do: return 429 with a "
    'Retry-After header, and add a dashboard panel for rejected requests.'
)
CI_NOTES = (
    'Moving CI from Jenkins to GitHub Actions. The lint and unit-test jobs are ported and green. The '
    'integration tests need a Postgres service container and I have not looked at that yet. The release '
    'job still runs on Jenkins because it needs the signing key.'
)

REPORTS_LINKS = ['https://github.com/example-org/reports/pull/42', 'https://github.com/example-org/reports/issues/37']
SEARCH_LINKS = ['https://github.com/example-org/search-api/pull/118']
CI_LINKS = ['https://github.com/example-org/platform/issues/203']

REPORTS_RESTATEMENT = (
    'The nightly reports are being moved from cron to a Redis-backed queue worker. daily-sales already runs '
    'on staging; I need to port weekly-inventory and monthly-finance and remove the cron entries after a '
    'week. I am blocked on ledger credentials for the finance report and on deciding how failures alert.'
)
# What the demo "AI" says about each restatement (a stand-in for compare_restatement).
RESTATEMENT_FLAGS = {REPORTS_RESTATEMENT: ['The restatement does not mention the cap of 3 retries per job.']}

# Canned AI drafts, keyed by the notes they were drafted from.
AI_DRAFTS = {
    REPORTS_NOTES: BriefDraft(
        progress='The nightly report job is moving from cron to a queue worker. "daily-sales" runs on staging and '
        'its output matches the old job.',
        decisions=[
            'Use the existing Redis instance instead of adding a new broker (ops wants no new service).',
            'Cap retries at 3 so a failing report cannot loop forever.',
        ],
        remaining_tasks=[
            'Port the "weekly-inventory" and "monthly-finance" reports.',
            'Remove the old cron entries after both reports have run on the worker for a week.',
        ],
        blockers=['The finance report needs read access to the ledger database; no credentials yet.'],
        references=[
            LinkReference(url=REPORTS_LINKS[0], title='Queue worker for nightly reports', note='(inferred) main PR'),
            LinkReference(url=REPORTS_LINKS[1], title='Retry policy for failed reports'),
        ],
        gaps=['No decision yet on how failed jobs should alert someone.'],
    ),
    SEARCH_NOTES: BriefDraft(
        progress='A token-bucket rate limiter per API key is implemented (PR 118). Anonymous traffic is not limited.',
        decisions=["Start at 60 requests per minute per key, based on last month's logs."],
        remaining_tasks=[
            'Return 429 with a Retry-After header when a key is over its limit.',
            'Add a dashboard panel for rejected requests.',
        ],
        blockers=[],
        references=[LinkReference(url=SEARCH_LINKS[0], title='Per-key token bucket', note='(inferred) main PR')],
        gaps=['The 60 requests per minute limit is not agreed with anyone.', 'No plan for anonymous traffic.'],
    ),
    CI_NOTES: BriefDraft(
        progress='Lint and unit-test jobs are ported to GitHub Actions and green. The release job is still on Jenkins.',
        decisions=[],
        remaining_tasks=[
            'Port the integration tests (they need a Postgres service container).',
            'Move the release job off Jenkins once the signing key is available.',
        ],
        blockers=['The release job needs the signing key, which Actions does not have.'],
        references=[LinkReference(url=CI_LINKS[0], title='Migrate CI to GitHub Actions')],
        gaps=['(inferred) No rollback plan if the Actions pipeline fails during a release.'],
    ),
}


class DemoPipeline:
    """Offline AI used only while seeding: returns the canned drafts above."""

    def draft_brief(self, notes: str, links: list[str]) -> BriefDraft:
        return AI_DRAFTS[notes].model_copy(deep=True)

    def compare_restatement(self, brief: BriefDraft, restatement: str) -> list[str]:
        return RESTATEMENT_FLAGS.get(restatement, [])


def _reset_pipeline_cache() -> None:
    get_settings.cache_clear()
    get_pipeline.cache_clear()


@contextmanager
def demo_pipeline() -> Generator[None]:
    """Select `DemoPipeline` for the duration of the block, then restore the previous setting."""
    previous = os.environ.get('AI_PIPELINE')
    os.environ['AI_PIPELINE'] = 'app.seed:DemoPipeline'
    _reset_pipeline_cache()
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop('AI_PIPELINE', None)
        else:
            os.environ['AI_PIPELINE'] = previous
        _reset_pipeline_cache()


def _account(db: Session, username: str) -> User:
    """The demo account, created with `DEMO_PASSWORD` if it does not exist. An existing one is left as it is."""
    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        user = User(username=username, password_hash=auth.hash_password(DEMO_PASSWORD))
        db.add(user)
        db.commit()
    return user


def seed(db: Session) -> list[Handoff]:
    """Add the demo accounts and the three demo handoffs, and return the handoffs (reports, search, CI).

    Does not check for existing handoffs. Accounts that already exist are reused with their own passwords.
    """
    sender = _account(db, DEMO_SENDER)
    _account(db, DEMO_RECEIVER)
    with demo_pipeline():
        # Waiting for the sender: the AI draft has not been reviewed yet.
        ci = services.create_handoff(
            db,
            sender,
            HandoffCreate(receiver=DEMO_RECEIVER, title='Migrate CI to GitHub Actions', notes=CI_NOTES, links=CI_LINKS),
        )

        # Released to the receiver, with one question still open.
        search = services.create_handoff(
            db,
            sender,
            HandoffCreate(
                receiver=DEMO_RECEIVER, title='Rate-limit the public search API', notes=SEARCH_NOTES, links=SEARCH_LINKS
            ),
        )
        services.approve(db, search, Actor.SENDER)
        services.ask_question(
            db, search, Actor.RECEIVER, 'Should anonymous requests share one bucket or be limited per IP?'
        )

        # Finished: edited by the sender, one question answered, restated and confirmed.
        reports = services.create_handoff(
            db,
            sender,
            HandoffCreate(
                receiver=DEMO_RECEIVER,
                title='Move nightly reports to a queue worker',
                notes=REPORTS_NOTES,
                links=REPORTS_LINKS,
            ),
        )
        edited = AI_DRAFTS[REPORTS_NOTES].model_copy(deep=True)
        edited.gaps = []
        edited.decisions.append('Failed jobs alert the #data-ops channel (decided after the AI draft).')
        services.edit_brief(db, reports, Actor.SENDER, edited)
        services.approve(db, reports, Actor.SENDER)
        question = services.ask_question(db, reports, Actor.RECEIVER, 'Who owns the ledger credentials?')
        services.answer_question(
            db, reports, Actor.SENDER, question.id, 'The finance platform team; ask in #fin-platform.'
        )
        services.restate(db, reports, Actor.RECEIVER, REPORTS_RESTATEMENT)
        services.confirm(db, reports, Actor.SENDER, 'Good. The retry cap of 3 is in the PR.')
    return [reports, search, ci]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Load demo handoffs into the database.')
    parser.add_argument('--force', action='store_true', help='add the demo data even if handoffs already exist')
    args = parser.parse_args(argv)

    with SessionLocal() as db:
        existing = db.scalar(select(func.count()).select_from(Handoff)) or 0
        if existing and not args.force:
            print(f'The database already has {existing} handoff(s); nothing added. Use --force to add the demo anyway.')
            return 1
        for handoff in seed(db):
            print(f'#{handoff.id} {handoff.state:<16} {handoff.title}')
    print(f'Sign in as {DEMO_SENDER} (sender) or {DEMO_RECEIVER} (receiver) with the password {DEMO_PASSWORD!r}.')
    print('An account that already existed keeps its own password.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
