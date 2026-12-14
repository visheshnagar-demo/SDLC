from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime


# ============================================================================
# Payment & Checkout Schemas
# ============================================================================


class CartItem(BaseModel):
    name: str
    quantity: int = 1
    unit_price: float


class CheckoutSessionRequest(BaseModel):
    amount: float = Field(gt=0, description="Amount in base currency")
    currency: str = Field(default="USD", description="Settlement/target currency")
    customer_email: str
    items: Optional[list[CartItem]] = Field(default_factory=list)


class CheckoutSessionResponse(BaseModel):
    session_id: str
    payment_intent_id: str
    client_secret: str
    base_amount: float
    base_currency: str
    target_amount: float
    target_currency: str
    exchange_rate: float


class DigitalWalletPaymentRequest(BaseModel):
    wallet_type: str = Field(description="apple_pay or google_pay")
    payment_token: str
    currency: str = "USD"
    amount: float = Field(gt=0)
    customer_email: Optional[str] = "customer@example.com"


class DigitalWalletPaymentResponse(BaseModel):
    transaction_id: str
    payment_intent_id: str
    wallet_type: str
    amount: float
    currency: str
    status: str


class ExchangeRatesResponse(BaseModel):
    base_currency: str
    rates: dict[str, float]
    timestamp: str


class RefundRequest(BaseModel):
    transaction_id: str
    amount: float = Field(gt=0)
    reason: str
    memo: Optional[str] = None


class RefundSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    transaction_id: str
    refund_amount: float
    currency: str
    reason: str
    memo: Optional[str] = None
    status: str
    created_at: Optional[datetime] = None


class TransactionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    payment_intent_id: str
    customer_email: str
    payment_method: str
    amount: float
    currency: str
    status: str
    created_at: Optional[datetime] = None


class TransactionDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    payment_intent_id: str
    customer_email: str
    payment_method: str
    amount: float
    base_currency: str
    target_currency: str
    converted_amount: float
    exchange_rate: float
    status: str
    refunded_amount: float
    remaining_refundable_balance: float
    refunds: list[RefundSummary] = Field(default_factory=list)
    created_at: Optional[datetime] = None


class AuditLogEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    transaction_id: Optional[str] = None
    event_type: str
    ip_address: str
    masked_payload: dict[str, Any]
    created_at: Optional[datetime] = None


# ============================================================================
# Auth & Hospital Management Schemas
# ============================================================================


class UserProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    username: Optional[str] = None
    medical_record_number: Optional[str] = None
    staff_id: Optional[str] = None
    full_name: Optional[str] = None
    department: Optional[str] = None
    phone_number: Optional[str] = None
    role: str
    mfa_enabled: bool = False
    is_active: bool = True
    is_verified: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    department: Optional[str] = None


class LoginRequest(BaseModel):
    identifier: str = Field(
        ...,
        description="User email, medical record number (MRN), staff ID, or username",
    )
    password: str = Field(..., min_length=1, description="User password")
    role: Optional[str] = Field(
        default=None,
        description="Optional targeted role filter (e.g. doctor, patient, staff, admin)",
    )
    remember_me: Optional[bool] = False


class LoginResponse(BaseModel):
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    role: Optional[str] = None
    user: Optional[UserProfile] = None
    mfa_required: bool = False
    mfa_token: Optional[str] = None
    message: str = "Login successful"


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    role: str = Field(default="patient", description="doctor, patient, staff, or admin")
    full_name: Optional[str] = None
    username: Optional[str] = None
    medical_record_number: Optional[str] = None
    staff_id: Optional[str] = None
    department: Optional[str] = None
    phone_number: Optional[str] = None


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = 3600


class MFASetupResponse(BaseModel):
    secret: str
    provisioning_uri: str
    qr_code_url: Optional[str] = None


class MFAVerifyRequest(BaseModel):
    code: str = Field(..., description="6-digit TOTP code")
    mfa_token: Optional[str] = Field(
        default=None,
        description="Temporary MFA token issued from initial login step if MFA was required",
    )


class MFAVerifyResponse(BaseModel):
    status: str = "success"
    message: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    user: Optional[UserProfile] = None


class LogoutResponse(BaseModel):
    status: str = "ok"
    message: str = "Logged out successfully"
