import uuid
import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status, Response
from sqlalchemy.orm import Session, selectinload
from server.database import get_db
from server.models import Order, OrderItem, MenuItem, User
from server.schemas import (
    OrderCreate,
    OrderResponse,
    OrderStatusUpdate,
)
from server.security import get_optional_user

router = APIRouter(prefix="/orders", tags=["orders"])

VALID_STATUSES = ["pending", "preparing", "ready", "delivered", "cancelled"]


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    if not payload.items:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Order must contain at least one item",
        )

    customer_email = payload.customer_email
    user_id = None

    if current_user:
        user_id = current_user.id
        if not customer_email:
            customer_email = current_user.email
    elif not customer_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Customer email is required for unauthenticated orders",
        )

    order_id = f"ord_{uuid.uuid4().hex[:12]}"
    total_amount = 0.0
    order_items = []

    for item_req in payload.items:
        menu_item = (
            db.query(MenuItem).filter(MenuItem.id == item_req.menu_item_id).first()
        )
        if not menu_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Menu item '{item_req.menu_item_id}' not found",
            )
        if not menu_item.is_available:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Menu item '{menu_item.name}' is currently unavailable",
            )

        subtotal = round(menu_item.price * item_req.quantity, 2)
        total_amount += subtotal

        order_item = OrderItem(
            id=str(uuid.uuid4()),
            order_id=order_id,
            menu_item_id=menu_item.id,
            item_name=menu_item.name,
            unit_price=menu_item.price,
            quantity=item_req.quantity,
            subtotal=subtotal,
        )
        order_items.append(order_item)

    order = Order(
        id=order_id,
        user_id=user_id,
        customer_email=customer_email,
        customer_name=payload.customer_name,
        table_number=payload.table_number,
        status="pending",
        total_amount=round(total_amount, 2),
        special_instructions=payload.special_instructions,
    )

    try:
        db.add(order)
        for oi in order_items:
            db.add(oi)
        db.commit()
        db.refresh(order)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create order: {str(e)}",
        )

    # Reload with items
    reloaded_order = (
        db.query(Order)
        .options(selectinload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )
    return OrderResponse.model_validate(reloaded_order)


@router.get("", response_model=List[OrderResponse])
def list_orders(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    email: Optional[str] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    query = db.query(Order).options(selectinload(Order.items))

    if current_user:
        if current_user.role in ["staff", "admin"]:
            if status_filter:
                query = query.filter(Order.status == status_filter.lower())
            if email:
                query = query.filter(Order.customer_email == email.lower())
        else:
            # Customer only sees their orders
            query = query.filter(
                (Order.user_id == current_user.id)
                | (Order.customer_email == current_user.email)
            )
            if status_filter:
                query = query.filter(Order.status == status_filter.lower())
    else:
        if email:
            query = query.filter(Order.customer_email == email.lower())
            if status_filter:
                query = query.filter(Order.status == status_filter.lower())
        else:
            # Require authentication to list all orders
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication or customer email required to view orders",
            )

    orders = query.order_by(Order.created_at.desc()).offset(skip).limit(limit).all()
    return [OrderResponse.model_validate(o) for o in orders]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    order = (
        db.query(Order)
        .options(selectinload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order '{order_id}' not found",
        )

    if current_user and current_user.role not in ["staff", "admin"]:
        if (
            order.user_id != current_user.id
            and order.customer_email != current_user.email
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view this order",
            )

    return OrderResponse.model_validate(order)


@router.patch("/{order_id}/status", response_model=OrderResponse)
@router.put("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: str,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    new_status = payload.status.strip().lower()
    if new_status not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status '{payload.status}'. Must be one of: {', '.join(VALID_STATUSES)}",
        )

    order = (
        db.query(Order)
        .options(selectinload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order '{order_id}' not found",
        )

    # If user is customer, they can only cancel pending order
    if current_user and current_user.role not in ["staff", "admin"]:
        if (
            order.user_id != current_user.id
            and order.customer_email != current_user.email
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not permitted to modify this order",
            )
        if new_status != "cancelled" or order.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customers can only cancel pending orders",
            )
    elif not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to update order status",
        )

    order.status = new_status
    order.updated_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(order)
    return OrderResponse.model_validate(order)


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order '{order_id}' not found",
        )

    if current_user and current_user.role not in ["staff", "admin"]:
        if (
            order.user_id != current_user.id
            and order.customer_email != current_user.email
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not permitted to cancel this order",
            )
        if order.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only pending orders can be cancelled",
            )
    elif not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to cancel order",
        )

    order.status = "cancelled"
    order.updated_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
