from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Header, status
from sqlalchemy import or_
from sqlalchemy.orm import Session
import jwt

from server.database import get_db
from server.models import User
from server.schemas import (
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    MFASetupResponse,
    MFAVerifyRequest,
    MFAVerifyResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserProfile,
    UserProfileUpdate,
)
from server.services.auth_service import (
    create_access_token,
    create_mfa_token,
    create_refresh_token,
    decode_token,
    generate_mfa_secret,
    generate_totp_uri,
    get_password_hash,
    verify_password,
    verify_totp_code,
)
from server.api.v1.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication & Hospital Portal"])


@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a doctor or patient using email, username, MRN, or staff ID."""
    identifier = request.identifier.strip()
    if not identifier or not request.password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Identifier and password are required",
        )

    # Search user by email, medical_record_number, staff_id, or username
    user = (
        db.query(User)
        .filter(
            or_(
                User.email == identifier,
                User.medical_record_number == identifier,
                User.staff_id == identifier,
                User.username == identifier,
            )
        )
        .first()
    )

    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials. Please verify your identifier and password.",
        )

    # Role validation if specified in request
    if request.role:
        target_role = request.role.strip().lower()
        user_role = (user.role or "").lower()

        if target_role in ("doctor", "staff"):
            if user_role not in ("doctor", "staff", "admin"):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Role mismatch: User is not authorized to access the Doctor/Staff portal.",
                )
        elif target_role in ("patient", "user"):
            if user_role not in ("patient", "user", "admin"):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Role mismatch: User is not authorized to access the Patient portal.",
                )
        elif target_role == "admin":
            if user_role != "admin":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Role mismatch: User is not authorized as an Administrator.",
                )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is currently deactivated or suspended.",
        )

    user_profile = UserProfile.model_validate(user)

    # MFA handling
    if user.mfa_enabled:
        mfa_token = create_mfa_token(subject=user.id)
        return LoginResponse(
            access_token=None,
            refresh_token=None,
            role=user.role,
            user=user_profile,
            mfa_required=True,
            mfa_token=mfa_token,
            message="Two-factor authentication code required to complete login.",
        )

    # Direct login token issuance
    access_token = create_access_token(
        subject=user.id,
        role=user.role,
        additional_claims={"email": user.email, "role": user.role},
    )
    refresh_token = create_refresh_token(subject=user.id)

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        role=user.role,
        user=user_profile,
        mfa_required=False,
        mfa_token=None,
        message="Login successful",
    )


@router.post(
    "/register", response_model=UserProfile, status_code=status.HTTP_201_CREATED
)
def register(request: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new user (patient or doctor)."""
    email = request.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email address already exists.",
        )

    if (
        request.username
        and db.query(User).filter(User.username == request.username).first()
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken.",
        )

    if (
        request.medical_record_number
        and db.query(User)
        .filter(User.medical_record_number == request.medical_record_number)
        .first()
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Medical record number (MRN) already registered.",
        )

    if (
        request.staff_id
        and db.query(User).filter(User.staff_id == request.staff_id).first()
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Staff ID already registered.",
        )

    user = User(
        email=email,
        username=request.username,
        medical_record_number=request.medical_record_number,
        staff_id=request.staff_id,
        full_name=request.full_name,
        department=request.department,
        phone_number=request.phone_number,
        hashed_password=get_password_hash(request.password),
        role=request.role.lower(),
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return UserProfile.model_validate(user)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(request: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Refresh an access token using a valid refresh token."""
    try:
        payload = decode_token(request.refresh_token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired. Please log in again.",
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type provided for refresh endpoint.",
        )

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account associated with refresh token is invalid or inactive.",
        )

    new_access_token = create_access_token(
        subject=user.id,
        role=user.role,
        additional_claims={"email": user.email, "role": user.role},
    )
    new_refresh_token = create_refresh_token(subject=user.id)

    return TokenResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=3600,
    )


@router.get("/profile", response_model=UserProfile)
@router.get("/me", response_model=UserProfile)
def get_profile(current_user: User = Depends(get_current_user)):
    """Get the authenticated user's profile."""
    return UserProfile.model_validate(current_user)


@router.put("/profile", response_model=UserProfile)
def update_profile(
    request: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update user profile information."""
    if request.full_name is not None:
        current_user.full_name = request.full_name
    if request.phone_number is not None:
        current_user.phone_number = request.phone_number
    if request.department is not None:
        current_user.department = request.department

    db.add(current_user)
    db.commit()
    db.refresh(current_user)

    return UserProfile.model_validate(current_user)


@router.post("/mfa/setup", response_model=MFASetupResponse)
def setup_mfa(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate a new TOTP secret for multi-factor authentication."""
    secret = generate_mfa_secret()
    current_user.mfa_secret = secret
    db.add(current_user)
    db.commit()

    provisioning_uri = generate_totp_uri(secret, current_user.email)

    return MFASetupResponse(
        secret=secret,
        provisioning_uri=provisioning_uri,
        qr_code_url=f"https://api.qrserver.com/v1/create-qr-code/?size=200x200&data={provisioning_uri}",
    )


@router.post("/mfa/verify", response_model=MFAVerifyResponse)
def verify_mfa(
    request: MFAVerifyRequest,
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
):
    """Verify an MFA code during login (with mfa_token) or during setup."""
    # Case 1: Verification during login step using mfa_token
    if request.mfa_token:
        try:
            payload = decode_token(request.mfa_token)
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="MFA token has expired. Please log in again.",
            )
        except jwt.PyJWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid MFA verification token.",
            )

        if payload.get("type") != "mfa_pending":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type for MFA verification.",
            )

        user_id = payload.get("sub")
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is invalid or inactive.",
            )

        if not verify_totp_code(user.mfa_secret or "", request.code):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired MFA verification code.",
            )

        access_token = create_access_token(
            subject=user.id,
            role=user.role,
            additional_claims={"email": user.email, "role": user.role},
        )
        refresh_token = create_refresh_token(subject=user.id)

        return MFAVerifyResponse(
            status="success",
            message="Two-factor authentication successful.",
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            user=UserProfile.model_validate(user),
        )

    # Case 2: Enabling MFA on authenticated user account
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header or mfa_token required for MFA verification.",
        )

    token = authorization.split(" ")[1]
    try:
        payload = decode_token(token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )

    if not user.mfa_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MFA setup has not been initiated. Please call /mfa/setup first.",
        )

    if not verify_totp_code(user.mfa_secret, request.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid MFA verification code.",
        )

    user.mfa_enabled = True
    db.add(user)
    db.commit()
    db.refresh(user)

    return MFAVerifyResponse(
        status="success",
        message="MFA has been successfully verified and enabled.",
        user=UserProfile.model_validate(user),
    )


@router.post("/mfa/disable", response_model=dict)
def disable_mfa(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Disable multi-factor authentication for the current user."""
    current_user.mfa_enabled = False
    current_user.mfa_secret = None
    db.add(current_user)
    db.commit()

    return {"status": "success", "message": "MFA has been disabled."}


@router.post("/logout", response_model=LogoutResponse)
def logout():
    """Logout endpoint to terminate session on client-side."""
    return LogoutResponse(
        status="ok",
        message="Successfully logged out from Hospital Management System portal.",
    )
