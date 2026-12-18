"""Handoff business logic. Every state change goes through `_transition`, guarded by state_machine."""

import logging

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.ai import interface as ai
from app.errors import ApiError
from app.models import BriefVersion, Confirmation, Handoff, Question, Restatement, Transition, User, utcnow
from app.schemas import HandoffCreate, is_github_url
from app.state_machine import (
    Actor,
    HandoffAction,
    HandoffEvent,
    HandoffState,
    InvalidTransition,
    check_action,
    next_state,
)
from handoff_ai import BriefDraft

log = logging.getLogger(__name__)


def get_handoff(db: Session, handoff_id: int, user: User) -> tuple[Handoff, Actor]:
    """The handoff and the user's part in it. Non-participants get the same 404 as a missing id."""
    handoff = db.get(Handoff, handoff_id)
    if handoff is not None and user.id == handoff.sender_id:
        return handoff, Actor.SENDER
    if handoff is not None and user.id == handoff.receiver_id:
        return handoff, Actor.RECEIVER
    raise ApiError(404, 'not_found', f'Handoff {handoff_id} not found')


def _transition(db: Session, handoff: Handoff, event: HandoffEvent, actor: Actor, target: HandoffState) -> None:
    """Persist a state change and its audit row. Callers must have validated it with next_state."""
    now = utcnow()
    source = handoff.state
    # Compare-and-set, like answer_question: if another request changed the state after this one loaded the handoff
    # (two tabs, both waiting on the AI), this one must not apply too and write a second audit row.
    changed = db.execute(
        update(Handoff)
        .where(Handoff.id == handoff.id, Handoff.state == source)
        .values(state=target, updated_at=now)
        .returning(Handoff.id)
    ).scalar_one_or_none()
    if changed is None:
        raise InvalidTransition(f"Cannot '{event}': the handoff changed while this request ran")
    db.add(
        Transition(
            handoff_id=handoff.id,
            event=event,
            from_state=source,
            to_state=target,
            actor=actor,
            created_at=now,
        )
    )


def _touch(handoff: Handoff) -> None:
    handoff.updated_at = utcnow()


def _add_brief(db: Session, handoff: Handoff, content: BriefDraft, source: str) -> None:
    db.add(
        BriefVersion(
            handoff_id=handoff.id,
            version=len(handoff.briefs) + 1,
            source=source,
            content=content.model_dump(mode='json'),
        )
    )
    db.flush()
    db.refresh(handoff, ['briefs'])


def current_brief(handoff: Handoff) -> BriefVersion | None:
    return handoff.briefs[-1] if handoff.briefs else None


def create_handoff(db: Session, sender: User, data: HandoffCreate) -> Handoff:
    """Submit, then draft with the AI. If drafting fails the handoff stays `submitted` for a retry."""
    receiver = db.scalar(select(User).where(User.username == data.receiver.lower()))
    if receiver is None:
        raise ApiError(422, 'unknown_receiver', f'No account named @{data.receiver.lower()}')
    if receiver.id == sender.id:
        raise ApiError(422, 'validation_error', 'You cannot hand off to yourself')
    handoff = Handoff(
        sender_id=sender.id,
        receiver_id=receiver.id,
        title=data.title,
        notes=data.notes,
        links=list(dict.fromkeys(str(url) for url in data.links)),  # drop repeats, keep order
        state=HandoffState.SUBMITTED,
    )
    db.add(handoff)
    db.flush()
    db.add(
        Transition(
            handoff_id=handoff.id,
            event=HandoffEvent.SUBMIT,
            from_state=None,
            to_state=HandoffState.SUBMITTED,
            actor=Actor.SENDER,
        )
    )
    db.commit()
    try:
        _draft(db, handoff, Actor.AI)
    # Any failure, not just AIPipelineError: the handoff is already saved, and a 500 would read as
    # "backend down" in the browser, so the sender would submit it again.
    except Exception:
        log.exception('AI draft failed for handoff %s', handoff.id)
        db.rollback()
    return handoff


def _draft(db: Session, handoff: Handoff, actor: Actor) -> None:
    target = next_state(HandoffState(handoff.state), HandoffEvent.DRAFT, actor)
    content = ai.draft_brief(handoff.notes, handoff.links)
    _add_brief(db, handoff, content, source='ai')
    _transition(db, handoff, HandoffEvent.DRAFT, actor, target)
    db.commit()


def redraft(db: Session, handoff: Handoff, actor: Actor) -> Handoff:
    _draft(db, handoff, actor)
    return handoff


def edit_brief(db: Session, handoff: Handoff, actor: Actor, content: BriefDraft) -> Handoff:
    # Checked here, not on schemas.Reference: that model also reads stored briefs, which may predate D-018.
    if bad := [r.url for r in content.references if not is_github_url(r.url)]:
        raise ApiError(422, 'validation_error', f'References must be github.com links: {", ".join(bad)}')
    check_action(HandoffState(handoff.state), HandoffAction.EDIT_BRIEF, actor)
    _add_brief(db, handoff, content, source='sender')
    _touch(handoff)
    db.commit()
    return handoff


def _simple_transition(db: Session, handoff: Handoff, event: HandoffEvent, actor: Actor) -> Handoff:
    target = next_state(HandoffState(handoff.state), event, actor)
    _transition(db, handoff, event, actor, target)
    db.commit()
    return handoff


def approve(db: Session, handoff: Handoff, actor: Actor) -> Handoff:
    return _simple_transition(db, handoff, HandoffEvent.APPROVE, actor)


def restate(db: Session, handoff: Handoff, actor: Actor, text: str) -> Handoff:
    target = next_state(HandoffState(handoff.state), HandoffEvent.RESTATE, actor)
    brief = current_brief(handoff)
    assert brief is not None  # approval requires a draft, so an approved handoff has a brief
    misunderstandings = ai.compare_restatement(BriefDraft(**brief.content), text)
    db.add(
        Restatement(
            handoff_id=handoff.id,
            brief_version=brief.version,
            text=text,
            misunderstandings=misunderstandings,
        )
    )
    _transition(db, handoff, HandoffEvent.RESTATE, actor, target)
    db.commit()
    db.refresh(handoff)
    return handoff


def _review_restatement(
    db: Session, handoff: Handoff, event: HandoffEvent, actor: Actor, accepted: bool, comment: str | None
) -> Handoff:
    target = next_state(HandoffState(handoff.state), event, actor)
    db.add(
        Confirmation(
            handoff_id=handoff.id,
            restatement_id=handoff.restatements[-1].id,
            accepted=accepted,
            comment=comment,
        )
    )
    _transition(db, handoff, event, actor, target)
    db.commit()
    db.refresh(handoff)
    return handoff


def request_revision(db: Session, handoff: Handoff, actor: Actor, comment: str) -> Handoff:
    return _review_restatement(db, handoff, HandoffEvent.REQUEST_REVISION, actor, False, comment)


def confirm(db: Session, handoff: Handoff, actor: Actor, comment: str | None) -> Handoff:
    return _review_restatement(db, handoff, HandoffEvent.CONFIRM, actor, True, comment)


def ask_question(db: Session, handoff: Handoff, actor: Actor, text: str) -> Question:
    check_action(HandoffState(handoff.state), HandoffAction.ASK_QUESTION, actor)
    question = Question(handoff_id=handoff.id, text=text)
    db.add(question)
    _touch(handoff)
    db.commit()
    return question


def answer_question(db: Session, handoff: Handoff, actor: Actor, question_id: int, answer: str) -> Question:
    check_action(HandoffState(handoff.state), HandoffAction.ANSWER_QUESTION, actor)
    question = db.get(Question, question_id)
    if question is None or question.handoff_id != handoff.id:
        raise ApiError(404, 'not_found', f'Question {question_id} not found')
    # Compare-and-set in SQL so simultaneous submissions cannot overwrite an answer.
    result = db.execute(
        update(Question)
        .where(Question.id == question_id, Question.answer.is_(None))
        .values(answer=answer, answered_at=utcnow())
        .returning(Question.id)
        .execution_options(synchronize_session=False)
    )
    if result.scalar_one_or_none() is None:
        raise ApiError(409, 'already_answered', 'Question has already been answered')
    db.refresh(question)
    _touch(handoff)
    db.commit()
    return question
