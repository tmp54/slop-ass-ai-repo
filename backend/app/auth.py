"""Accounts and bearer-token sessions. Prototype-grade: stdlib scrypt, tokens never expire (D-019)."""

import hashlib
import hmac
import secrets
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import AuthToken, User

_SCRYPT_N = 2**14  # tests lower it: the cost is per account, not per request


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f'{salt.hex()}${hashlib.scrypt(password.encode(), salt=salt, n=_SCRYPT_N, r=8, p=1).hex()}'


def verify_password(password: str, stored: str) -> bool:
    salt, digest = stored.split('$')
    candidate = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=_SCRYPT_N, r=8, p=1)
    return hmac.compare_digest(candidate.hex(), digest)


# Checked against when the username is unknown, so every failed sign-in costs one scrypt and its timing does not
# reveal which usernames are registered. No password matches it.
_NO_ACCOUNT = f'{"00" * 16}${"00" * 64}'


def authenticate(db: Session, username: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.username == username.lower()))
    matches = verify_password(password, user.password_hash if user else _NO_ACCOUNT)
    return user if user and matches else None


def _digest(token: str) -> str:
    # Only the hash is stored, so a leaked database does not leak usable tokens.
    return hashlib.sha256(token.encode()).hexdigest()


def issue_token(db: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    db.add(AuthToken(token_hash=_digest(token), user_id=user.id))
    db.commit()
    return token


def _bearer(authorization: str | None) -> str | None:
    scheme, _, token = (authorization or '').partition(' ')
    return token if scheme.lower() == 'bearer' and token else None


def get_user(db: Annotated[Session, Depends(get_db)], authorization: Annotated[str | None, Header()] = None) -> User:
    token = _bearer(authorization)
    row = db.scalar(select(AuthToken).where(AuthToken.token_hash == _digest(token))) if token else None
    if row is None:
        raise ApiError(401, 'unauthenticated', 'Sign in to continue')
    return row.user


def revoke_token(db: Session, authorization: str | None) -> None:
    if token := _bearer(authorization):
        row = db.scalar(select(AuthToken).where(AuthToken.token_hash == _digest(token)))
        if row:
            db.delete(row)
            db.commit()
