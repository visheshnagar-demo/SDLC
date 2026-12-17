import uuid
import datetime
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from server.models import (
    User,
    MenuItem,
    CartItem,
    Order,
    OrderItem,
    OrderStatusLog,
)
from server.schemas import (
    OrderCreate,
    CartResponse,
    CartItemResponse,
)

VALID_STATUSES = {"Pending", "Preparing", "Ready", "Completed", "Cancelled"}


# ==========================================
# CART OPERATIONS
# ==========================================


def get_user_cart(db: Session, user_id: str) -> CartResponse:
    cart_items = db.query(CartItem).filter(CartItem.user_id == user_id).all()
    item_responses = []
    total_items = 0
    total_amount = 0.0

    for ci in cart_items:
        menu_item = db.query(MenuItem).filter(MenuItem.id == ci.item_id).first()
        item_name = menu_item.name if menu_item else "Unknown Item"
        unit_price = menu_item.price if menu_item else 0.0
        subtotal = round(unit_price * ci.quantity, 2)
        total_items += ci.quantity
        total_amount += subtotal

        item_responses.append(
            CartItemResponse(
                id=ci.id,
                user_id=ci.user_id,
                item_id=ci.item_id,
                quantity=ci.quantity,
                special_instructions=ci.special_instructions,
                item_name=item_name,
                unit_price=unit_price,
                subtotal=subtotal,
                created_at=ci.created_at,
            )
        )

    return CartResponse(
        items=item_responses,
        total_items=total_items,
        total_amount=round(total_amount, 2),
    )


def add_item_to_cart(
    db: Session,
    user_id: str,
    item_id: str,
    quantity: int = 1,
    special_instructions: Optional[str] = None,
) -> CartResponse:
    menu_item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not menu_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Menu item with id '{item_id}' not found",
        )
    if not menu_item.is_available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Menu item '{menu_item.name}' is currently unavailable",
        )

    existing_ci = (
        db.query(CartItem)
        .filter(CartItem.user_id == user_id, CartItem.item_id == item_id)
        .first()
    )

    if existing_ci:
        existing_ci.quantity += quantity
        if special_instructions:
            existing_ci.special_instructions = special_instructions
    else:
        new_ci = CartItem(
            id=str(uuid.uuid4()),
            user_id=user_id,
            item_id=item_id,
            quantity=quantity,
            special_instructions=special_instructions,
        )
        db.add(new_ci)

    db.commit()
    return get_user_cart(db, user_id)


def update_cart_item_quantity(
    db: Session,
    user_id: str,
    item_id: str,
    quantity: int,
    special_instructions: Optional[str] = None,
) -> CartResponse:
    cart_item = (
        db.query(CartItem)
        .filter(CartItem.user_id == user_id, CartItem.item_id == item_id)
        .first()
    )
    if not cart_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with id '{item_id}' not found in cart",
        )

    if quantity <= 0:
        db.delete(cart_item)
    else:
        cart_item.quantity = quantity
        if special_instructions is not None:
            cart_item.special_instructions = special_instructions

    db.commit()
    return get_user_cart(db, user_id)


def remove_item_from_cart(db: Session, user_id: str, item_id: str) -> CartResponse:
    cart_item = (
        db.query(CartItem)
        .filter(CartItem.user_id == user_id, CartItem.item_id == item_id)
        .first()
    )
    if not cart_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with id '{item_id}' not found in cart",
        )
    db.delete(cart_item)
    db.commit()
    return get_user_cart(db, user_id)


def clear_user_cart(db: Session, user_id: str) -> None:
    db.query(CartItem).filter(CartItem.user_id == user_id).delete()
    db.commit()


# ==========================================
# ORDER OPERATIONS
# ==========================================


def place_order(db: Session, user: User, data: OrderCreate) -> Order:
    items_to_order = []

    if data.use_cart or not data.items:
        # Build order from user's active cart
        cart_items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
        if not cart_items:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot place order: Cart is empty and no items were provided",
            )
        for ci in cart_items:
            menu_item = db.query(MenuItem).filter(MenuItem.id == ci.item_id).first()
            if not menu_item:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Menu item '{ci.item_id}' in cart no longer exists",
                )
            if not menu_item.is_available:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Menu item '{menu_item.name}' is currently unavailable",
                )
            items_to_order.append(
                {
                    "item_id": menu_item.id,
                    "item_name": menu_item.name,
                    "unit_price": menu_item.price,
                    "quantity": ci.quantity,
                    "special_instructions": ci.special_instructions,
                    "prep_time": menu_item.preparation_time_minutes,
                }
            )
    else:
        # Build order from explicitly provided items list
        for item_spec in data.items:
            menu_item = (
                db.query(MenuItem).filter(MenuItem.id == item_spec.item_id).first()
            )
            if not menu_item:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Menu item '{item_spec.item_id}' not found",
                )
            if not menu_item.is_available:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Menu item '{menu_item.name}' is currently unavailable",
                )
            items_to_order.append(
                {
                    "item_id": menu_item.id,
                    "item_name": menu_item.name,
                    "unit_price": menu_item.price,
                    "quantity": item_spec.quantity,
                    "special_instructions": item_spec.special_instructions,
                    "prep_time": menu_item.preparation_time_minutes,
                }
            )

    if not items_to_order:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order must contain at least one item",
        )

    # Calculate total and estimated delivery time
    total_amount = sum(item["unit_price"] * item["quantity"] for item in items_to_order)
    max_prep_time = max(item.get("prep_time", 15) for item in items_to_order)
    estimated_delivery_minutes = max_prep_time + 15

    order_id = f"ord_{uuid.uuid4().hex[:12]}"
    order = Order(
        id=order_id,
        user_id=user.id,
        customer_name=data.customer_name or user.full_name or user.email,
        customer_email=user.email,
        customer_phone=data.customer_phone,
        delivery_address=data.delivery_address,
        total_amount=round(total_amount, 2),
        status="Pending",
        notes=data.notes,
        payment_method=data.payment_method,
        estimated_delivery_minutes=estimated_delivery_minutes,
    )
    db.add(order)
    db.flush()

    for item in items_to_order:
        subtotal = round(item["unit_price"] * item["quantity"], 2)
        order_item = OrderItem(
            id=str(uuid.uuid4()),
            order_id=order.id,
            item_id=item["item_id"],
            item_name=item["item_name"],
            unit_price=item["unit_price"],
            quantity=item["quantity"],
            subtotal=subtotal,
            special_instructions=item["special_instructions"],
        )
        db.add(order_item)

    # Initial status log
    status_log = OrderStatusLog(
        id=str(uuid.uuid4()),
        order_id=order.id,
        from_status=None,
        to_status="Pending",
        changed_by_id=user.id,
        notes="Order placed successfully",
        timestamp=datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None),
    )
    db.add(status_log)

    # If ordered using cart, clear cart
    if data.use_cart or not data.items:
        db.query(CartItem).filter(CartItem.user_id == user.id).delete()

    db.commit()
    db.refresh(order)
    return order


def get_order_by_id(db: Session, order_id: str, user: User) -> Order:
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order with id '{order_id}' not found",
        )

    # Permission check: customer can only view own order; staff/admin can view any
    user_role = user.role.lower()
    if user_role not in ["admin", "staff"] and order.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this order",
        )

    return order


def list_orders(
    db: Session,
    user: User,
    status_filter: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Order]:
    query = db.query(Order)
    user_role = user.role.lower()

    if user_role not in ["admin", "staff"]:
        query = query.filter(Order.user_id == user.id)

    if status_filter:
        query = query.filter(Order.status == status_filter)

    return query.order_by(Order.created_at.desc()).offset(skip).limit(limit).all()


def update_order_status(
    db: Session,
    order_id: str,
    new_status: str,
    actor: User,
    notes: Optional[str] = None,
) -> Order:
    if new_status not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status '{new_status}'. Allowed: {sorted(list(VALID_STATUSES))}",
        )

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order with id '{order_id}' not found",
        )

    actor_role = actor.role.lower()

    # RBAC logic for status updates:
    if actor_role not in ["admin", "staff"]:
        # Regular customer can only cancel their own order and only if still Pending
        if order.user_id != actor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this order",
            )
        if new_status != "Cancelled":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customers can only cancel pending orders",
            )
        if order.status != "Pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot cancel order in '{order.status}' status",
            )

    old_status = order.status
    order.status = new_status
    order.updated_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    status_log = OrderStatusLog(
        id=str(uuid.uuid4()),
        order_id=order.id,
        from_status=old_status,
        to_status=new_status,
        changed_by_id=actor.id,
        notes=notes or f"Status changed from {old_status} to {new_status}",
        timestamp=datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None),
    )
    db.add(status_log)
    db.commit()
    db.refresh(order)
    return order
