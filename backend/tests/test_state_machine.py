import itertools

import pytest

from app import state_machine as sm
from app.state_machine import Actor, HandoffAction, HandoffEvent, HandoffState

VALID = [
    (HandoffState.SUBMITTED, HandoffEvent.DRAFT, Actor.AI, HandoffState.AI_DRAFTED),
    (HandoffState.SUBMITTED, HandoffEvent.DRAFT, Actor.SENDER, HandoffState.AI_DRAFTED),
    (HandoffState.AI_DRAFTED, HandoffEvent.DRAFT, Actor.SENDER, HandoffState.AI_DRAFTED),
    (HandoffState.AI_DRAFTED, HandoffEvent.DRAFT, Actor.AI, HandoffState.AI_DRAFTED),
    (HandoffState.AI_DRAFTED, HandoffEvent.APPROVE, Actor.SENDER, HandoffState.SENDER_APPROVED),
    (HandoffState.SENDER_APPROVED, HandoffEvent.RESTATE, Actor.RECEIVER, HandoffState.RECEIVER_RESTATED),
    (HandoffState.RECEIVER_RESTATED, HandoffEvent.REQUEST_REVISION, Actor.SENDER, HandoffState.SENDER_APPROVED),
    (HandoffState.RECEIVER_RESTATED, HandoffEvent.CONFIRM, Actor.SENDER, HandoffState.SENDER_CONFIRMED),
    (HandoffState.SENDER_CONFIRMED, HandoffEvent.COMPLETE, Actor.SENDER, HandoffState.COMPLETED),
]
TRANSITION_EVENTS = [e for e in HandoffEvent if e != HandoffEvent.SUBMIT]


@pytest.mark.parametrize('state,event,actor,target', VALID)
def test_valid_transitions(state: HandoffState, event: HandoffEvent, actor: Actor, target: HandoffState) -> None:
    assert sm.next_state(state, event, actor) == target


def test_every_other_combination_is_rejected() -> None:
    valid = {(s, e, a) for s, e, a, _ in VALID}
    for state, event, actor in itertools.product(HandoffState, TRANSITION_EVENTS, Actor):
        if (state, event, actor) in valid:
            continue
        with pytest.raises((sm.ForbiddenActor, sm.InvalidTransition)):
            sm.next_state(state, event, actor)


def test_wrong_actor_is_forbidden_wrong_state_is_invalid() -> None:
    with pytest.raises(sm.ForbiddenActor):
        sm.next_state(HandoffState.AI_DRAFTED, HandoffEvent.APPROVE, Actor.RECEIVER)
    with pytest.raises(sm.InvalidTransition):
        sm.next_state(HandoffState.SUBMITTED, HandoffEvent.APPROVE, Actor.SENDER)


@pytest.mark.parametrize('event', [e for e in TRANSITION_EVENTS if e != HandoffEvent.DRAFT])
def test_ai_can_never_trigger_anything_but_draft(event: HandoffEvent) -> None:
    for state in HandoffState:
        with pytest.raises(sm.ForbiddenActor):
            sm.next_state(state, event, Actor.AI)


def test_completed_is_terminal() -> None:
    for event, actor in itertools.product(TRANSITION_EVENTS, Actor):
        with pytest.raises((sm.ForbiddenActor, sm.InvalidTransition)):
            sm.next_state(HandoffState.COMPLETED, event, actor)


def test_only_sender_can_reach_completed() -> None:
    for actor in (Actor.AI, Actor.RECEIVER):
        with pytest.raises(sm.ForbiddenActor):
            sm.next_state(HandoffState.SENDER_CONFIRMED, HandoffEvent.COMPLETE, actor)


def test_actions() -> None:
    sm.check_action(HandoffState.AI_DRAFTED, HandoffAction.EDIT_BRIEF, Actor.SENDER)
    sm.check_action(HandoffState.SENDER_APPROVED, HandoffAction.ASK_QUESTION, Actor.RECEIVER)
    sm.check_action(HandoffState.RECEIVER_RESTATED, HandoffAction.ANSWER_QUESTION, Actor.SENDER)
    with pytest.raises(sm.InvalidTransition):
        sm.check_action(HandoffState.SENDER_CONFIRMED, HandoffAction.ASK_QUESTION, Actor.RECEIVER)
    with pytest.raises(sm.ForbiddenActor):
        sm.check_action(HandoffState.AI_DRAFTED, HandoffAction.EDIT_BRIEF, Actor.RECEIVER)


def test_available_events() -> None:
    assert 'approve' in sm.available_events(HandoffState.AI_DRAFTED, Actor.SENDER)
    assert sm.available_events(HandoffState.AI_DRAFTED, Actor.RECEIVER) == []
    assert sm.available_events(HandoffState.COMPLETED, Actor.SENDER) == []


def test_available_actions_are_separate_from_events() -> None:
    assert sm.available_actions(HandoffState.AI_DRAFTED, Actor.SENDER) == [HandoffAction.EDIT_BRIEF]
    assert 'edit_brief' not in sm.available_events(HandoffState.AI_DRAFTED, Actor.SENDER)
    assert sm.available_actions(HandoffState.SENDER_APPROVED, Actor.RECEIVER) == [HandoffAction.ASK_QUESTION]
    assert sm.available_actions(HandoffState.COMPLETED, Actor.SENDER) == []
