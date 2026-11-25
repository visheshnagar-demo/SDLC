from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from datetime import datetime
import re


# --- Auth Schemas ---


class LoginRequest(BaseModel):
    identifier: str = Field(
        ...,
        min_length=1,
        description="Email address, medical staff ID, or medical record number",
    )
    password: str = Field(
        ..., min_length=8, description="Password (at least 8 characters)"
    )
    role: str = Field(..., description="Selected role for login: 'doctor' or 'patient'")

    @field_validator("identifier")
    @classmethod
    def validate_identifier(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Identifier cannot be blank")
        # If it contains an @, validate email format
        if "@" in s:
            email_pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
            if not re.match(email_pattern, s) or ".." in s:
                raise ValueError("Invalid email syntax")
        return s

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in ["doctor", "patient", "admin", "user"]:
            raise ValueError("Role must be 'doctor' or 'patient'")
        return s

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        return v


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: Optional[str] = "User"
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 3600
    user: UserResponse


class LogoutResponse(BaseModel):
    message: str


class AuthEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: Optional[str] = None
    identifier: str
    event_type: str
    role: Optional[str] = None
    ip_address: str
    details: Optional[str] = "{}"
    created_at: Optional[datetime] = None


class DashboardResponse(BaseModel):
    portal_type: str
    message: str
    user: UserResponse
    accessible_features: list[str] = Field(default_factory=list)


# --- Existing Payment Schemas ---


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
