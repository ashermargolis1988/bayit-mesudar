import os
from hashlib import sha256
from secrets import token_urlsafe
from time import time

from ..repositories import sessions, users as user_repository
from ..schemas import User, UserCreateInternal
from ..security import hash_password, verify_password
from . import users

SESSION_SECONDS = int(os.getenv("BAYIT_SESSION_SECONDS", "604800"))
if SESSION_SECONDS <= 0:
    raise ValueError("BAYIT_SESSION_SECONDS must be positive")
_DUMMY_HASH = hash_password(token_urlsafe())


def _token_id(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def _new_session() -> tuple[str, tuple[str, int]]:
    token = token_urlsafe(32)
    return token, (_token_id(token), int(time()) + SESSION_SECONDS)


def register(name: str, email: str, password: str) -> tuple[User, str]:
    token, session = _new_session()
    payload = UserCreateInternal(name=name, email=email, password_hash=hash_password(password))
    user = users.create_user(payload, session=session)
    return user, token


def login(email: str, password: str) -> tuple[User, str] | None:
    row = user_repository.get_user_by_email(email.lower())
    password_hash = row["password_hash"] if row is not None else _DUMMY_HASH
    valid = verify_password(password, password_hash)
    if row is None or not valid or row["disabled_at"] is not None:
        return None
    token, (session_id, expires_at) = _new_session()
    sessions.start(session_id, row["id"], expires_at)
    return User.model_validate(row), token


def current_user(token: str) -> User | None:
    row = sessions.current_user(_token_id(token), int(time()))
    return User.model_validate(row) if row is not None else None


def logout(token: str) -> None:
    sessions.end(_token_id(token))
