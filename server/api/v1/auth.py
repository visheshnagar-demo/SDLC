from typing import Optional
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session
from server.database import get_db
from server.dependencies.auth import get_current_user
from server.models import User, AuthEvent
from server.schemas import (
    LoginRequest,
    TokenResponse,
    UserResponse,
    LogoutResponse,
    AuthEventResponse,
)
from server.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip_address = request.client.host if request.client else "127.0.0.1"
    auth_result = AuthService.authenticate(
        db=db,
        identifier=payload.identifier,
        password=payload.password,
        requested_role=payload.role,
        ip_address=ip_address,
    )
    return auth_result


@router.post("/logout", response_model=LogoutResponse, status_code=status.HTTP_200_OK)
def logout(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address = request.client.host if request.client else "127.0.0.1"
    if current_user:
        AuthService.log_auth_event(
            db=db,
            user_id=current_user.id,
            identifier=current_user.email,
            event_type="LOGOUT",
            role=current_user.role,
            ip_address=ip_address,
            details="User logged out",
        )
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/events", response_model=list[AuthEventResponse])
def get_auth_events(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    events = (
        db.query(AuthEvent)
        .order_by(AuthEvent.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return events
