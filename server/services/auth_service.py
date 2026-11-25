import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from server.database import verify_password
from server.dependencies.auth import create_access_token
from server.models import User, AuthEvent


class AuthService:
    @staticmethod
    def log_auth_event(
        db: Session,
        user_id: Optional[str],
        identifier: str,
        event_type: str,
        role: Optional[str],
        ip_address: str = "127.0.0.1",
        details: str = "{}",
    ) -> AuthEvent:
        try:
            event = AuthEvent(
                id=str(uuid.uuid4()),
                user_id=user_id,
                identifier=identifier,
                event_type=event_type,
                role=role,
                ip_address=ip_address,
                details=details,
            )
            db.add(event)
            db.commit()
            db.refresh(event)
            return event
        except Exception:
            db.rollback()
            return None

    @classmethod
    def authenticate(
        cls,
        db: Session,
        identifier: str,
        password: str,
        requested_role: str,
        ip_address: str = "127.0.0.1",
    ) -> dict:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        clean_identifier = identifier.strip()
        clean_role = requested_role.strip().lower()

        # Find user by email or staff id (case-insensitive)
        user = (
            db.query(User)
            .filter(func.lower(User.email) == clean_identifier.lower())
            .first()
        )

        if not user:
            cls.log_auth_event(
                db,
                user_id=None,
                identifier=clean_identifier,
                event_type="LOGIN_FAILED",
                role=clean_role,
                ip_address=ip_address,
                details="User not found",
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
            )

        # 1. Check account lockout state
        if user.locked_until and user.locked_until > now:
            cls.log_auth_event(
                db,
                user_id=user.id,
                identifier=clean_identifier,
                event_type="ACCOUNT_LOCKED",
                role=clean_role,
                ip_address=ip_address,
                details="Attempted login on active locked account",
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Account temporarily locked due to multiple failed login"
                    " attempts. Try again in 15 minutes."
                ),
            )
        elif user.locked_until and user.locked_until <= now:
            # Lock has expired; reset lockout
            user.failed_attempts = 0
            user.locked_until = None
            db.commit()

        # 2. Check role match (Admins can log in through any role interface)
        user_role = (user.role or "").lower()
        if user_role != clean_role and user_role != "admin":
            cls.log_auth_event(
                db,
                user_id=user.id,
                identifier=clean_identifier,
                event_type="ROLE_MISMATCH",
                role=clean_role,
                ip_address=ip_address,
                details=f"User role is '{user.role}', attempted as '{requested_role}'",
            )
            expected_role_display = "Doctor" if user_role == "doctor" else "Patient"
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Account exists under a different role. Please select"
                    f" {expected_role_display}."
                ),
            )

        # 3. Verify password
        if not verify_password(password, user.hashed_password):
            user.failed_attempts = (user.failed_attempts or 0) + 1
            if user.failed_attempts >= 5:
                user.locked_until = now + timedelta(minutes=15)
                db.commit()
                cls.log_auth_event(
                    db,
                    user_id=user.id,
                    identifier=clean_identifier,
                    event_type="ACCOUNT_LOCKED",
                    role=clean_role,
                    ip_address=ip_address,
                    details="Account locked after reaching 5 failed attempts",
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=(
                        "Account temporarily locked due to multiple failed"
                        " login attempts. Try again in 15 minutes."
                    ),
                )
            else:
                db.commit()
                cls.log_auth_event(
                    db,
                    user_id=user.id,
                    identifier=clean_identifier,
                    event_type="LOGIN_FAILED",
                    role=clean_role,
                    ip_address=ip_address,
                    details=f"Password incorrect. Failed attempt {user.failed_attempts}/5",
                )
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid credentials",
                )

        # 4. Successful login: reset failed attempts
        user.failed_attempts = 0
        user.locked_until = None
        db.commit()

        # 5. Issue JWT access token (60 min expiry)
        token_payload = {
            "sub": user.id,
            "email": user.email,
            "name": user.name or "User",
            "role": user.role,
        }
        access_token = create_access_token(
            token_payload, expires_delta=timedelta(minutes=60)
        )

        cls.log_auth_event(
            db,
            user_id=user.id,
            identifier=clean_identifier,
            event_type="LOGIN_SUCCESS",
            role=user.role,
            ip_address=ip_address,
            details="User successfully logged in",
        )

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": 3600,
            "user": user,
        }
