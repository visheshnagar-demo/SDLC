from typing import Any, Optional, List
from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime


# ==========================================
# AUTH SCHEMAS
# ==========================================
class LoginRequest(BaseModel):
    email: str = Field(..., description="User email address")
    password: str = Field(..., description="User password")


class RegisterRequest(BaseModel):
    email: str = Field(..., description="User email address")
    password: str = Field(
        ..., min_length=6, description="User password (min 6 characters)"
    )
    role: Optional[str] = Field(
        default="customer", description="Role: customer, staff, admin"
    )


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    role: str
    is_active: bool
    is_verified: bool = True
    created_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user: UserResponse


# ==========================================
# MENU SCHEMAS
# ==========================================
class MenuItemBase(BaseModel):
    name: str = Field(..., min_length=1, description="Item name")
    description: Optional[str] = Field(default=None, description="Item description")
    price: float = Field(..., gt=0, description="Price in USD")
    is_available: bool = Field(default=True, description="Availability flag")
    image_url: Optional[str] = Field(default=None, description="Image URL")


class MenuItemCreate(MenuItemBase):
    category_id: str = Field(..., description="ID of category")


class MenuItemUpdate(BaseModel):
    category_id: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = Field(default=None, gt=0)
    is_available: Optional[bool] = None
    image_url: Optional[str] = None


class MenuItemResponse(MenuItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category_id: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, description="Category name")
    description: Optional[str] = Field(default=None, description="Category description")


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class CategoryResponse(CategoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    items: List[MenuItemResponse] = Field(default_factory=list)


class MenuAvailabilityToggle(BaseModel):
    is_available: bool


class MenuOverviewResponse(BaseModel):
    categories: List[CategoryResponse]
    total_items: int


# ==========================================
# ORDERING SCHEMAS
# ==========================================
class OrderItemCreate(BaseModel):
    menu_item_id: str = Field(..., description="ID of menu item to order")
    quantity: int = Field(..., gt=0, description="Quantity to order")


class OrderCreate(BaseModel):
    items: List[OrderItemCreate] = Field(
        ..., min_length=1, description="List of items in order"
    )
    customer_email: Optional[str] = Field(default=None, description="Customer email")
    customer_name: Optional[str] = Field(default=None, description="Customer name")
    table_number: Optional[str] = Field(
        default=None, description="Table number if dine-in"
    )
    special_instructions: Optional[str] = Field(
        default=None, description="Special preparation requests"
    )


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    menu_item_id: Optional[str] = None
    item_name: str
    unit_price: float
    quantity: int
    subtotal: float
    created_at: Optional[datetime] = None


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: Optional[str] = None
    customer_email: str
    customer_name: Optional[str] = None
    table_number: Optional[str] = None
    status: str
    total_amount: float
    special_instructions: Optional[str] = None
    items: List[OrderItemResponse] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class OrderStatusUpdate(BaseModel):
    status: str = Field(
        ..., description="New status: pending, preparing, ready, delivered, cancelled"
    )


# ==========================================
# EXISTING PAYMENT / CHECKOUT SCHEMAS (Preserved)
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
