from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app import auth, seed
from app.config import get_settings
from app.db import Base, make_engine
from app.models import Handoff, Transition, User
from app.state_machine import HandoffState


@pytest.fixture
def db(tmp_path: Path) -> Iterator[Session]:
    engine = make_engine(f'sqlite:///{tmp_path / "seed.db"}')
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        yield session
    engine.dispose()


def test_seed_creates_one_handoff_per_state(db: Session) -> None:
    reports, search, ci = seed.seed(db)

    assert [h.state for h in (reports, search, ci)] == [
        HandoffState.COMPLETED,
        HandoffState.SENDER_APPROVED,
        HandoffState.AI_DRAFTED,
    ]
    assert db.scalar(select(func.count()).select_from(Handoff)) == 3


def test_seed_goes_through_the_state_machine(db: Session) -> None:
    reports, _, _ = seed.seed(db)

    events = [t.event for t in db.scalars(select(Transition).where(Transition.handoff_id == reports.id))]
    assert events == ['submit', 'draft', 'approve', 'restate', 'confirm']
    assert [b.source for b in reports.briefs] == ['ai', 'sender']
    assert reports.questions[0].answer is not None
    assert reports.restatements[0].misunderstandings  # the demo AI flagged something for the sender to read


def test_seed_leaves_a_question_open_for_the_demo(db: Session) -> None:
    _, search, _ = seed.seed(db)

    assert [q.answer for q in search.questions] == [None]


def test_seed_does_not_change_the_configured_pipeline(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('AI_PIPELINE', 'app.ai.stub:StubPipeline')

    seed.seed(db)

    assert get_settings().ai_pipeline == 'app.ai.stub:StubPipeline'


def test_seed_creates_the_demo_accounts_and_assigns_them(db: Session) -> None:
    handoffs = seed.seed(db)

    users = {u.username: u for u in db.scalars(select(User))}
    assert set(users) == {seed.DEMO_SENDER, seed.DEMO_RECEIVER}
    assert all(auth.verify_password(seed.DEMO_PASSWORD, u.password_hash) for u in users.values())
    assert {h.sender_id for h in handoffs} == {users[seed.DEMO_SENDER].id}
    assert {h.receiver_id for h in handoffs} == {users[seed.DEMO_RECEIVER].id}


def test_seed_reuses_existing_accounts(db: Session) -> None:
    db.add(User(username=seed.DEMO_SENDER, password_hash=auth.hash_password('my-own-password')))
    db.commit()

    seed.seed(db)

    assert db.scalar(select(func.count()).select_from(User)) == 2
    sender = db.scalar(select(User).where(User.username == seed.DEMO_SENDER))
    assert sender is not None
    assert auth.verify_password('my-own-password', sender.password_hash)
