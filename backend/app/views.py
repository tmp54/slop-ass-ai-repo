"""Build response models from ORM rows, applying role-based visibility."""

from app.models import Handoff
from app.schemas import BriefVersion, HandoffDetail, HandoffSummary
from app.services import current_brief
from app.state_machine import Actor, HandoffState, available_actions, available_events

_RECEIVER_VISIBLE = {
    HandoffState.SENDER_APPROVED,
    HandoffState.RECEIVER_RESTATED,
    HandoffState.COMPLETED,
}


def summary(handoff: Handoff, role: Actor) -> HandoffSummary:
    last = handoff.transitions[-1] if handoff.transitions else None
    return HandoffSummary(
        id=handoff.id,
        title=handoff.title,
        state=handoff.state,
        question_count=len(handoff.questions),
        unanswered_count=sum(1 for q in handoff.questions if q.answer is None),
        last_event=last.event if last else None,
        last_actor=last.actor if last else None,
        role=role,
        sender=handoff.sender.username if handoff.sender else '',
        receiver=handoff.receiver.username if handoff.receiver else '',
        created_at=handoff.created_at,
        updated_at=handoff.updated_at,
    )


def detail(handoff: Handoff, role: Actor) -> HandoffDetail:
    brief = current_brief(handoff)
    state = HandoffState(handoff.state)
    # Until the sender approves, a receiver sees only the title and progress, not the sender's input (D-017).
    hidden = role == Actor.RECEIVER and state not in _RECEIVER_VISIBLE
    return HandoffDetail(
        **summary(handoff, role).model_dump(),
        notes=None if hidden else handoff.notes,
        links=[] if hidden else handoff.links,
        brief=BriefVersion.model_validate(brief) if brief and not hidden else None,
        questions=handoff.questions,
        restatements=handoff.restatements,
        confirmations=handoff.confirmations,
        transitions=handoff.transitions,
        available_events=available_events(state, role),
        available_actions=available_actions(state, role),
    )
