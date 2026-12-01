"""Pydantic request and response models. Class names become the OpenAPI schema names the frontend uses."""

from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, PlainSerializer, field_validator

from app.ai.interface import BriefDraft, LinkReference
from app.state_machine import Actor, HandoffAction, HandoffEvent, HandoffState


class Reference(LinkReference):
    """A link cited in the brief. Fields are redeclared without defaults so the API requires them."""

    title: str | None
    note: str | None


class BriefContent(BriefDraft):
    """The six sections of a brief. API-side name for the AI's `BriefDraft`, with every field required."""

    decisions: list[str]
    remaining_tasks: list[str]
    blockers: list[str]
    # list is invariant, so ty flags the narrower item type; Pydantic validates the override correctly.
    references: list[Reference]  # ty: ignore[incompatible-attribute-override]
    gaps: list[str]


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any


class ErrorBody(BaseModel):
    error: ErrorDetail


def _to_utc_z(value: datetime) -> str:
    return value.replace(tzinfo=UTC).isoformat().replace('+00:00', 'Z')


UtcDatetime = Annotated[datetime, PlainSerializer(_to_utc_z, return_type=str)]


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class HandoffCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    notes: str = Field(min_length=1, max_length=20000)
    links: list[AnyHttpUrl] = Field(default_factory=list, max_length=20)

    @field_validator('title', 'notes')
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError('must not be blank')
        return value


class TextBody(BaseModel):
    text: str = Field(min_length=1, max_length=10000)

    @field_validator('text')
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError('must not be blank')
        return value


class AnswerBody(BaseModel):
    answer: str = Field(min_length=1, max_length=10000)

    @field_validator('answer')
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError('must not be blank')
        return value


class RevisionBody(BaseModel):
    comment: str = Field(min_length=1, max_length=10000)


class ConfirmBody(BaseModel):
    comment: str | None = Field(default=None, max_length=10000)


class BriefVersion(_Out):
    version: int
    source: Literal['ai', 'sender']
    created_at: UtcDatetime
    content: BriefContent


class Question(_Out):
    id: int
    text: str
    answer: str | None
    created_at: UtcDatetime
    answered_at: UtcDatetime | None


class Restatement(_Out):
    id: int
    brief_version: int
    text: str
    misunderstandings: list[str]
    created_at: UtcDatetime


class Confirmation(_Out):
    id: int
    restatement_id: int
    accepted: bool
    comment: str | None
    created_at: UtcDatetime


class Transition(_Out):
    event: HandoffEvent
    from_state: HandoffState | None
    to_state: HandoffState
    actor: Actor
    created_at: UtcDatetime


class HandoffSummary(BaseModel):
    id: int
    title: str
    state: HandoffState
    question_count: int
    created_at: UtcDatetime
    updated_at: UtcDatetime


class HandoffDetail(HandoffSummary):
    notes: str | None
    links: list[str]
    brief: BriefVersion | None
    questions: list[Question]
    restatements: list[Restatement]
    confirmations: list[Confirmation]
    transitions: list[Transition]
    available_events: list[HandoffEvent]
    available_actions: list[HandoffAction]
