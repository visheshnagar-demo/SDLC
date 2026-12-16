import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from server.database import get_db, get_password_hash
from server.models import User
from server.schemas import (
    LoginRequest,
    LoginResponse,
    UserResponse,
    UserRegisterRequest,
)
from server.services.auth_service import (
    authenticate_user,
    create_access_token,
    decode_access_token,
    get_redirect_url,
)

router = APIRouter(prefix="/auth", tags=["auth"])
security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub") or payload.get("user_id")
    email = payload.get("email")

    user = None
    if user_id:
        user = db.query(User).filter(User.id == str(user_id)).first()
    if not user and email:
        user = db.query(User).filter(User.email.ilike(str(email))).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or credentials invalid.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is deactivated.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    user = authenticate_user(
        db=db,
        email=payload.email,
        password=payload.password,
        requested_role=payload.role,
    )

    claims = {
        "sub": str(user.id),
        "user_id": str(user.id),
        "email": str(user.email),
        "role": str(user.role).lower(),
    }
    token = create_access_token(claims)
    redirect_url = get_redirect_url(user.role)

    user_resp = UserResponse(
        id=str(user.id),
        email=str(user.email),
        role=str(user.role).lower(),
        is_active=bool(user.is_active),
        is_verified=bool(user.is_verified),
        created_at=user.created_at,
    )

    return LoginResponse(
        access_token=token,
        token_type="bearer",
        user=user_resp,
        redirect_url=redirect_url,
        expires_in=3600,
    )


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return UserResponse(
        id=str(current_user.id),
        email=str(current_user.email),
        role=str(current_user.role).lower(),
        is_active=bool(current_user.is_active),
        is_verified=bool(current_user.is_verified),
        created_at=current_user.created_at,
    )


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
):
    normalized_email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email.ilike(normalized_email)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User with email '{payload.email}' already exists.",
        )

    new_user = User(
        id=str(uuid.uuid4()),
        email=normalized_email,
        hashed_password=get_password_hash(payload.password),
        role=payload.role.strip().lower() if payload.role else "patient",
        is_active=True,
        is_verified=True,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return UserResponse(
        id=str(new_user.id),
        email=str(new_user.email),
        role=str(new_user.role).lower(),
        is_active=bool(new_user.is_active),
        is_verified=bool(new_user.is_verified),
        created_at=new_user.created_at,
    )
