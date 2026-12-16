import datetime
from typing import Optional
from jose import jwt, JWTError, ExpiredSignatureError
import bcrypt
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from server.config import settings
from server.models import User

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )
    except Exception:
        return False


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
    encoded_jwt = jwt.encode(
        to_encode, settings.JWT_SECRET_KEY, algorithm=JWT_ALGORITHM
    )
    return encoded_jwt


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def authenticate_user(
    db: Session,
    email: str,
    password: str,
    requested_role: Optional[str] = None,
) -> User:
    normalized_email = email.strip().lower() if email else ""
    user = db.query(User).filter(User.email.ilike(normalized_email)).first()

    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is deactivated.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if requested_role:
        norm_req_role = requested_role.strip().lower()
        norm_user_role = (user.role or "").strip().lower()
        if norm_req_role != norm_user_role and norm_user_role != "admin":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid credentials for the selected role: '{requested_role}'.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    return user


def get_redirect_url(role: str) -> str:
    norm_role = (role or "").strip().lower()
    if norm_role == "doctor":
        return "/doctor/dashboard"
    elif norm_role == "patient":
        return "/patient/dashboard"
    elif norm_role == "admin":
        return "/admin/dashboard"
    return f"/{norm_role}/dashboard" if norm_role else "/dashboard"
