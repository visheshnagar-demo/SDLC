import datetime
from typing import Optional
import jwt
from sqlalchemy.orm import Session
from server.config import settings
from server.models import User
from server.database import verify_password, get_password_hash

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


def create_access_token(
    data: dict, expires_delta: Optional[datetime.timedelta] = None
) -> str:
    to_encode = data.copy()
    now = datetime.datetime.now(datetime.timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": now})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None


def authenticate_user(
    db: Session,
    identifier: str,
    password: str,
    expected_role: Optional[str] = None,
) -> tuple[Optional[User], Optional[str]]:
    """
    Returns (user, error_message).
    If authentication succeeds, returns (user, None).
    If authentication fails, returns (None, error_detail).
    """
    if not identifier or not password:
        return None, "Email/username and password are required"

    user = db.query(User).filter(User.email == identifier.strip().lower()).first()
    if not user:
        return None, "Invalid email or password"

    if not verify_password(password, str(user.hashed_password)):
        return None, "Invalid email or password"

    if not user.is_active:
        return None, "User account is inactive"

    if expected_role:
        if str(user.role).lower() != expected_role.strip().lower():
            return (
                None,
                f"Account role mismatch: expected {expected_role.lower()}, user has role {str(user.role).lower()}",
            )

    return user, None


__all__ = [
    "create_access_token",
    "decode_access_token",
    "authenticate_user",
    "get_password_hash",
    "verify_password",
    "ALGORITHM",
    "ACCESS_TOKEN_EXPIRE_MINUTES",
]
