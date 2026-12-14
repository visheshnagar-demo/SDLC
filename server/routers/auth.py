from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from server.config import settings
from server.database import get_db
from server.models import AuthAuditLog, User
from server.schemas import (
    LoginRequest,
    MessageResponse,
    TokenResponse,
    UserCreate,
    UserResponse,
)
from server.security import (
    create_access_token,
    decode_access_token,
    get_password_hash,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
security_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = payload.get("sub")
    user_email = payload.get("email")
    user = None
    if user_id:
        user = db.query(User).filter(User.id == user_id).first()
    if not user and user_email:
        user = db.query(User).filter(User.email == user_email).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive",
        )
    return user


def require_role(*allowed_roles: str):
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if (
            current_user.role.lower() not in [r.lower() for r in allowed_roles]
            and current_user.role.lower() != "admin"
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: requires one of roles {[r.capitalize() for r in allowed_roles]}",
            )
        return current_user

    return role_checker


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
def register(user_in: UserCreate, request: Request, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user_in.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    if user_in.medical_record_number:
        mrn_check = (
            db.query(User)
            .filter(User.medical_record_number == user_in.medical_record_number)
            .first()
        )
        if mrn_check:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Medical Record Number already registered",
            )

    normalized_role = user_in.role.lower()
    if normalized_role not in ["doctor", "patient", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role. Must be 'doctor', 'patient', or 'admin'.",
        )

    hashed_pw = get_password_hash(user_in.password)
    user = User(
        email=user_in.email,
        name=user_in.name,
        hashed_password=hashed_pw,
        role=normalized_role,
        medical_record_number=user_in.medical_record_number,
        is_active=True,
        is_verified=True,
    )
    db.add(user)

    audit = AuthAuditLog(
        user_id=user.id,
        event_type="REGISTER",
        identifier=user.email,
        role=normalized_role,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    db.add(audit)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login(login_data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ident = login_data.identifier.strip()
    user = (
        db.query(User)
        .filter((User.email == ident) | (User.medical_record_number == ident))
        .first()
    )

    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    if not user:
        audit = AuthAuditLog(
            user_id=None,
            event_type="LOGIN_FAILURE",
            identifier=ident,
            role=login_data.role,
            ip_address=client_ip,
            user_agent=user_agent,
        )
        db.add(audit)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid identifier or password",
        )

    if not verify_password(login_data.password, user.hashed_password):
        user.failed_attempts += 1
        audit = AuthAuditLog(
            user_id=user.id,
            event_type="LOGIN_FAILURE",
            identifier=ident,
            role=login_data.role,
            ip_address=client_ip,
            user_agent=user_agent,
        )
        db.add(audit)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid identifier or password",
        )

    if login_data.role:
        requested_role = login_data.role.strip().lower()
        if user.role.lower() != requested_role and user.role.lower() != "admin":
            audit = AuthAuditLog(
                user_id=user.id,
                event_type="LOGIN_FAILURE_ROLE_MISMATCH",
                identifier=ident,
                role=login_data.role,
                ip_address=client_ip,
                user_agent=user_agent,
            )
            db.add(audit)
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Account exists under a different role. Please select {user.role.capitalize()}.",
            )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is currently inactive",
        )

    user.failed_attempts = 0
    audit = AuthAuditLog(
        user_id=user.id,
        event_type="LOGIN_SUCCESS",
        identifier=ident,
        role=user.role,
        ip_address=client_ip,
        user_agent=user_agent,
    )
    db.add(audit)
    db.commit()
    db.refresh(user)

    token_payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role,
        "name": user.name,
    }
    token = create_access_token(data=token_payload)

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/logout", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    audit = AuthAuditLog(
        user_id=current_user.id,
        event_type="LOGOUT",
        identifier=current_user.email,
        role=current_user.role,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    db.add(audit)
    db.commit()
    return MessageResponse(message="Successfully logged out")
