"""Handoff lifecycle rules. Pure logic: no database, no HTTP. See docs/state-machine.md."""

from dataclasses import dataclass
from enum import StrEnum


class HandoffState(StrEnum):
    SUBMITTED = 'submitted'
    AI_DRAFTED = 'ai_drafted'
    SENDER_APPROVED = 'sender_approved'
    RECEIVER_RESTATED = 'receiver_restated'
    SENDER_CONFIRMED = 'sender_confirmed'
    COMPLETED = 'completed'


class Actor(StrEnum):
    SENDER = 'sender'
    RECEIVER = 'receiver'
    AI = 'ai'


class HandoffEvent(StrEnum):
    SUBMIT = 'submit'
    DRAFT = 'draft'
    APPROVE = 'approve'
    RESTATE = 'restate'
    REQUEST_REVISION = 'request_revision'
    CONFIRM = 'confirm'
    COMPLETE = 'complete'


class HandoffAction(StrEnum):
    """Operations that are guarded like events but do not change state."""

    EDIT_BRIEF = 'edit_brief'
    ASK_QUESTION = 'ask_question'
    ANSWER_QUESTION = 'answer_question'


class ForbiddenActor(Exception):
    """The actor may never perform this operation."""


class InvalidTransition(Exception):
    """The handoff is in a state that does not allow this operation."""


@dataclass(frozen=True)
class Rule:
    sources: frozenset[HandoffState]
    actors: frozenset[Actor]
    target: HandoffState | None = None  # None for non-transition actions


def _rule(sources: set[HandoffState], actors: set[Actor], target: HandoffState | None = None) -> Rule:
    return Rule(frozenset(sources), frozenset(actors), target)


_QA_STATES = {HandoffState.SENDER_APPROVED, HandoffState.RECEIVER_RESTATED}

# The AI actor appears only on DRAFT. It can never approve, confirm or complete.
TRANSITIONS: dict[HandoffEvent, Rule] = {
    HandoffEvent.DRAFT: _rule(
        {HandoffState.SUBMITTED, HandoffState.AI_DRAFTED}, {Actor.AI, Actor.SENDER}, HandoffState.AI_DRAFTED
    ),
    HandoffEvent.APPROVE: _rule({HandoffState.AI_DRAFTED}, {Actor.SENDER}, HandoffState.SENDER_APPROVED),
    HandoffEvent.RESTATE: _rule({HandoffState.SENDER_APPROVED}, {Actor.RECEIVER}, HandoffState.RECEIVER_RESTATED),
    HandoffEvent.REQUEST_REVISION: _rule(
        {HandoffState.RECEIVER_RESTATED}, {Actor.SENDER}, HandoffState.SENDER_APPROVED
    ),
    HandoffEvent.CONFIRM: _rule({HandoffState.RECEIVER_RESTATED}, {Actor.SENDER}, HandoffState.SENDER_CONFIRMED),
    HandoffEvent.COMPLETE: _rule({HandoffState.SENDER_CONFIRMED}, {Actor.SENDER}, HandoffState.COMPLETED),
}

ACTIONS: dict[HandoffAction, Rule] = {
    HandoffAction.EDIT_BRIEF: _rule({HandoffState.AI_DRAFTED}, {Actor.SENDER}),
    HandoffAction.ASK_QUESTION: _rule(_QA_STATES, {Actor.RECEIVER}),
    HandoffAction.ANSWER_QUESTION: _rule(_QA_STATES, {Actor.SENDER}),
}


def _check(rule: Rule, name: str, state: HandoffState, actor: Actor) -> None:
    """Actor guard first (403), then state guard (409)."""
    if actor not in rule.actors:
        raise ForbiddenActor(f"Role '{actor}' may not perform '{name}'")
    if state not in rule.sources:
        raise InvalidTransition(f"Cannot '{name}' while handoff is '{state}'")


def next_state(state: HandoffState, event: HandoffEvent, actor: Actor) -> HandoffState:
    """Return the state after `event`, or raise if the actor or state is not allowed."""
    rule = TRANSITIONS[event]
    _check(rule, event, state, actor)
    assert rule.target is not None
    return rule.target


def check_action(state: HandoffState, action: HandoffAction, actor: Actor) -> None:
    _check(ACTIONS[action], action, state, actor)


def available_events(state: HandoffState, actor: Actor) -> list[HandoffEvent]:
    """Events `actor` may trigger right now (for UI buttons)."""
    return [name for name, rule in TRANSITIONS.items() if actor in rule.actors and state in rule.sources]


def available_actions(state: HandoffState, actor: Actor) -> list[HandoffAction]:
    """Actions `actor` may perform right now (for UI buttons)."""
    return [name for name, rule in ACTIONS.items() if actor in rule.actors and state in rule.sources]
