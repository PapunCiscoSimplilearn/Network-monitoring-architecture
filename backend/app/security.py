from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from app.config import JWT_ALGORITHM, JWT_EXPIRATION_MINUTES, get_jwt_secret

password_hash = PasswordHash.recommended()
_DUMMY_HASH = password_hash.hash("dummy-password-not-used-for-login")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return password_hash.verify(password, hashed_password)
    except (ValueError, UnknownHashError):
        password_hash.verify(password, _DUMMY_HASH)
        return False


def verify_unknown_password(password: str) -> None:
    password_hash.verify(password, _DUMMY_HASH)


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=JWT_EXPIRATION_MINUTES)},
        get_jwt_secret(), algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> int:
    claims = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM],
                        options={"require": ["sub", "iat", "exp"]})
    subject = claims["sub"]
    if not isinstance(subject, str) or not subject.isascii() or not subject.isdecimal():
        raise jwt.InvalidTokenError("Invalid subject")
    user_id = int(subject)
    if user_id < 1 or user_id > 9223372036854775807:
        raise jwt.InvalidTokenError("Invalid subject")
    return user_id