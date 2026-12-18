from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app import auth, services, views
from app.db import get_db
from app.errors import ApiError
from app.models import Handoff, User
from app.schemas import (
    AnswerBody,
    BriefContent,
    ConfirmBody,
    Credentials,
    ErrorBody,
    HandoffCreate,
    HandoffDetail,
    HandoffSummary,
    LoginBody,
    Question,
    RevisionBody,
    TextBody,
)
from app.schemas import (
    Session as SessionOut,
)
from app.schemas import (
    User as UserOut,
)
from app.state_machine import Actor

# Documents the shape errors.py returns; also replaces FastAPI's default 422 schema, which is wrong here.
router = APIRouter(responses={status: {'model': ErrorBody} for status in (400, 401, 403, 404, 409, 422, 502)})

Db = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(auth.get_user)]


def get_access(handoff_id: int, db: Db, user: CurrentUser) -> tuple[Handoff, Actor]:
    return services.get_handoff(db, handoff_id, user)


Access = Annotated[tuple[Handoff, Actor], Depends(get_access)]


@router.get('/health')
def health() -> dict[str, str]:
    return {'status': 'ok'}


@router.post('/auth/register', status_code=201)
def register(body: Credentials, db: Db) -> SessionOut:
    user = User(username=body.username.lower(), password_hash=auth.hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Generic on purpose: the public sign-up form must not confirm that a username is registered.
        message = 'Could not create the account. Try another username, or sign in if you already have one.'
        raise ApiError(400, 'registration_failed', message) from None
    return SessionOut(username=user.username, token=auth.issue_token(db, user))


@router.post('/auth/login')
def login(body: LoginBody, db: Db) -> SessionOut:
    user = auth.authenticate(db, body.username, body.password)
    if user is None:
        raise ApiError(401, 'invalid_credentials', 'Wrong username or password')
    return SessionOut(username=user.username, token=auth.issue_token(db, user))


@router.post('/auth/logout', status_code=204)
def logout(db: Db, _user: CurrentUser, authorization: Annotated[str | None, Header()] = None) -> None:
    auth.revoke_token(db, authorization)


@router.get('/users')
def list_users(db: Db, user: CurrentUser) -> list[UserOut]:
    """Everyone the caller can hand off to: every account but their own, for the receiver picker."""
    # shortcut: returns every account and the client filters; add a search term and a limit past a few hundred users
    users = db.scalars(select(User).where(User.id != user.id).order_by(User.username))
    return [UserOut.model_validate(u) for u in users]


@router.post('/handoffs', status_code=201)
def create_handoff(body: HandoffCreate, db: Db, user: CurrentUser) -> HandoffDetail:
    return views.detail(services.create_handoff(db, user, body), Actor.SENDER)


@router.get('/handoffs')
def list_handoffs(db: Db, user: CurrentUser) -> list[HandoffSummary]:
    # selectinload: summary() reads questions, transitions and both participants, which would otherwise cost queries per
    # handoff
    handoffs = db.scalars(
        select(Handoff)
        .where(or_(Handoff.sender_id == user.id, Handoff.receiver_id == user.id))
        .options(
            selectinload(Handoff.questions),
            selectinload(Handoff.transitions),
            selectinload(Handoff.sender),
            selectinload(Handoff.receiver),
        )
        .order_by(Handoff.id.desc())
    )
    return [views.summary(h, Actor.SENDER if h.sender_id == user.id else Actor.RECEIVER) for h in handoffs]


@router.get('/handoffs/{handoff_id}')
def get_handoff(access: Access) -> HandoffDetail:
    return views.detail(*access)


@router.post('/handoffs/{handoff_id}/draft')
def redraft(db: Db, access: Access) -> HandoffDetail:
    handoff, role = access
    return views.detail(services.redraft(db, handoff, role), role)


@router.put('/handoffs/{handoff_id}/brief')
def edit_brief(body: BriefContent, db: Db, access: Access) -> HandoffDetail:
    handoff, role = access
    return views.detail(services.edit_brief(db, handoff, role, body), role)


@router.post('/handoffs/{handoff_id}/approve')
def approve(db: Db, access: Access) -> HandoffDetail:
    handoff, role = access
    return views.detail(services.approve(db, handoff, role), role)


@router.post('/handoffs/{handoff_id}/restatements', status_code=201)
def restate(body: TextBody, db: Db, access: Access) -> HandoffDetail:
    handoff, role = access
    return views.detail(services.restate(db, handoff, role, body.text), role)


@router.post('/handoffs/{handoff_id}/request-revision')
def request_revision(body: RevisionBody, db: Db, access: Access) -> HandoffDetail:
    handoff, role = access
    return views.detail(services.request_revision(db, handoff, role, body.comment), role)


@router.post('/handoffs/{handoff_id}/confirm')
def confirm(db: Db, access: Access, body: ConfirmBody | None = None) -> HandoffDetail:
    handoff, role = access
    comment = body.comment if body else None
    return views.detail(services.confirm(db, handoff, role, comment), role)


@router.post('/handoffs/{handoff_id}/questions', status_code=201)
def ask_question(body: TextBody, db: Db, access: Access) -> Question:
    handoff, role = access
    return Question.model_validate(services.ask_question(db, handoff, role, body.text))


@router.post('/handoffs/{handoff_id}/questions/{question_id}/answer')
def answer_question(question_id: int, body: AnswerBody, db: Db, access: Access) -> Question:
    handoff, role = access
    return Question.model_validate(services.answer_question(db, handoff, role, question_id, body.answer))
