"""Pydantic request and response models. Class names become the OpenAPI schema names the frontend uses."""

import re
from datetime import UTC, datetime
from typing import Annotated, Any, Literal
from urllib.parse import urlsplit

from pydantic import AfterValidator, AnyHttpUrl, BaseModel, ConfigDict, Field, PlainSerializer
from pydantic_core import PydanticCustomError

from app.state_machine import Actor, HandoffAction, HandoffEvent, HandoffState
from handoff_ai import BriefDraft, LinkReference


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


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError('must not be blank')
    return value


NonBlank = Annotated[str, AfterValidator(_not_blank)]


def is_github_url(url: str) -> bool:
    """An http(s) link on github.com: the AI reads only GitHub PRs and issues, so briefs cite nothing else (D-018)."""
    try:
        parts = urlsplit(url)
        return parts.scheme in ('http', 'https') and parts.hostname in ('github.com', 'www.github.com')
    except ValueError:  # malformed, e.g. an unclosed IPv6 bracket
        return False


def _github(url: AnyHttpUrl) -> AnyHttpUrl:
    if not is_github_url(str(url)):
        raise ValueError('must be a github.com link')
    return url


GitHubUrl = Annotated[AnyHttpUrl, AfterValidator(_github)]


_USERNAME = re.compile(r'[A-Za-z0-9_-]{3,32}')


# The account rules are checked in validators rather than Field constraints so `details[].msg` is a sentence the
# sign-in form shows as-is (LoginView repeats the rules and messages). The schema still documents the constraints.
def _username(value: str) -> str:
    if not _USERNAME.fullmatch(value):
        raise PydanticCustomError('username', 'Use 3–32 letters, digits, “_” or “-”.')
    return value


def _password(value: str) -> str:
    if len(value) < 8:
        raise PydanticCustomError('password', 'Use at least 8 characters.')
    if len(value) > 128:
        raise PydanticCustomError('password', 'Use at most 128 characters.')
    return value


Username = Annotated[
    str,
    AfterValidator(_username),
    Field(json_schema_extra={'minLength': 3, 'maxLength': 32, 'pattern': '^[A-Za-z0-9_-]+$'}),
]
Password = Annotated[str, AfterValidator(_password), Field(json_schema_extra={'minLength': 8, 'maxLength': 128})]


class Credentials(BaseModel):
    username: Username
    password: Password


class LoginBody(BaseModel):
    """Any strings: a sign-in that breaks the account rules just fails like a wrong password (no 422 hints)."""

    username: str
    password: str


class User(_Out):
    username: str


class Session(User):
    token: str


class HandoffCreate(BaseModel):
    receiver: Username
    title: NonBlank = Field(min_length=1, max_length=200)
    notes: NonBlank = Field(min_length=1, max_length=20000)
    links: list[GitHubUrl] = Field(default_factory=list, max_length=20)


class TextBody(BaseModel):
    text: NonBlank = Field(min_length=1, max_length=10000)


class AnswerBody(BaseModel):
    answer: NonBlank = Field(min_length=1, max_length=10000)


class RevisionBody(BaseModel):
    comment: NonBlank = Field(min_length=1, max_length=10000)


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
    unanswered_count: int  # questions the sender has not answered yet
    # The latest state change and who made it, so a list can show "bob restated"; null before the first change
    last_event: HandoffEvent | None
    last_actor: Actor | None
    role: Actor  # the caller's part in this handoff
    sender: str
    receiver: str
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
