from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime


# ==========================================
# AUTHENTICATION & USER SCHEMAS
# ==========================================


class UserRegister(BaseModel):
    email: str
    password: str = Field(min_length=6)
    full_name: Optional[str] = None
    role: Optional[str] = "customer"


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: Optional[str] = None
    role: str
    is_active: bool
    is_verified: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None


# ==========================================
# MENU MANAGEMENT SCHEMAS
# ==========================================


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    is_active: bool = True
    display_order: int = 0


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = None
    is_active: Optional[bool] = None
    display_order: Optional[int] = None


class MenuItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category_id: str
    name: str
    description: Optional[str] = None
    price: float
    is_available: bool
    image_url: Optional[str] = None
    preparation_time_minutes: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: Optional[str] = None
    is_active: bool
    display_order: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class CategoryDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: Optional[str] = None
    is_active: bool
    display_order: int
    items: list[MenuItemResponse] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class MenuItemCreate(BaseModel):
    category_id: str
    name: str = Field(min_length=1, max_length=150)
    description: Optional[str] = None
    price: float = Field(gt=0, description="Price must be greater than zero")
    is_available: bool = True
    image_url: Optional[str] = None
    preparation_time_minutes: int = Field(default=15, ge=1)


class MenuItemUpdate(BaseModel):
    category_id: Optional[str] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    description: Optional[str] = None
    price: Optional[float] = Field(default=None, gt=0)
    is_available: Optional[bool] = None
    image_url: Optional[str] = None
    preparation_time_minutes: Optional[int] = Field(default=None, ge=1)


# ==========================================
# CART MANAGEMENT SCHEMAS
# ==========================================


class CartItemAdd(BaseModel):
    item_id: str
    quantity: int = Field(default=1, ge=1)
    special_instructions: Optional[str] = None


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1)
    special_instructions: Optional[str] = None


class CartItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    item_id: str
    quantity: int
    special_instructions: Optional[str] = None
    item_name: Optional[str] = None
    unit_price: Optional[float] = None
    subtotal: Optional[float] = None
    created_at: Optional[datetime] = None


class CartResponse(BaseModel):
    items: list[CartItemResponse] = Field(default_factory=list)
    total_items: int = 0
    total_amount: float = 0.0


# ==========================================
# ORDERING & REAL-TIME TRACKING SCHEMAS
# ==========================================


class OrderItemCreate(BaseModel):
    item_id: str
    quantity: int = Field(default=1, ge=1)
    special_instructions: Optional[str] = None


class OrderCreate(BaseModel):
    items: Optional[list[OrderItemCreate]] = None
    use_cart: bool = False
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    delivery_address: Optional[str] = None
    notes: Optional[str] = None
    payment_method: str = "card"


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    order_id: str
    item_id: Optional[str] = None
    item_name: str
    unit_price: float
    quantity: int
    subtotal: float
    special_instructions: Optional[str] = None


class OrderStatusLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    order_id: str
    from_status: Optional[str] = None
    to_status: str
    changed_by_id: Optional[str] = None
    notes: Optional[str] = None
    timestamp: datetime


class OrderStatusUpdate(BaseModel):
    status: str = Field(description="Pending, Preparing, Ready, Completed, Cancelled")
    notes: Optional[str] = None


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    delivery_address: Optional[str] = None
    total_amount: float
    status: str
    notes: Optional[str] = None
    payment_method: str
    estimated_delivery_minutes: int
    items: list[OrderItemResponse] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class OrderDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    delivery_address: Optional[str] = None
    total_amount: float
    status: str
    notes: Optional[str] = None
    payment_method: str
    estimated_delivery_minutes: int
    items: list[OrderItemResponse] = Field(default_factory=list)
    status_history: list[OrderStatusLogResponse] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class OrderTrackingResponse(BaseModel):
    order_id: str
    status: str
    estimated_delivery_minutes: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    status_history: list[OrderStatusLogResponse] = Field(default_factory=list)


# ==========================================
# PRE-EXISTING PAYMENT & REFUND SCHEMAS
# ==========================================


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
