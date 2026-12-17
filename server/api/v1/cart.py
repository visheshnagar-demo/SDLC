from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from server.database import get_db
from server.auth import get_current_user
from server.models import User
from server.schemas import (
    CartItemAdd,
    CartItemUpdate,
    CartResponse,
)
from server.services import order_service

router = APIRouter(prefix="/cart", tags=["Cart Management"])


@router.get(
    "",
    response_model=CartResponse,
    summary="Get current user's shopping cart",
)
def get_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return order_service.get_user_cart(db, current_user.id)


@router.post(
    "/items",
    response_model=CartResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add an item to shopping cart",
)
def add_to_cart(
    item_data: CartItemAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return order_service.add_item_to_cart(
        db,
        user_id=current_user.id,
        item_id=item_data.item_id,
        quantity=item_data.quantity,
        special_instructions=item_data.special_instructions,
    )


@router.put(
    "/items/{item_id}",
    response_model=CartResponse,
    summary="Update item quantity or special instructions in cart",
)
def update_cart_item(
    item_id: str,
    item_data: CartItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return order_service.update_cart_item_quantity(
        db,
        user_id=current_user.id,
        item_id=item_id,
        quantity=item_data.quantity,
        special_instructions=item_data.special_instructions,
    )


@router.delete(
    "/items/{item_id}",
    response_model=CartResponse,
    summary="Remove an item from shopping cart",
)
def remove_from_cart(
    item_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return order_service.remove_item_from_cart(db, current_user.id, item_id)


@router.delete(
    "",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Clear all items from shopping cart",
)
def clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order_service.clear_user_cart(db, current_user.id)
    return None
