from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from server.database import get_db
from server.auth import get_current_user
from server.models import User
from server.schemas import (
    OrderCreate,
    OrderResponse,
    OrderDetailResponse,
    OrderStatusUpdate,
    OrderTrackingResponse,
)
from server.services import order_service

router = APIRouter(prefix="/orders", tags=["Ordering & Tracking"])


@router.post(
    "",
    response_model=OrderDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Place a new order (from items list or active cart)",
)
def create_order(
    order_data: OrderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = order_service.place_order(db, user=current_user, data=order_data)
    return OrderDetailResponse.model_validate(order)


@router.get(
    "",
    response_model=list[OrderResponse],
    summary="List orders for current user (or all orders for Staff/Admin)",
)
def get_orders(
    status_filter: Optional[str] = Query(
        default=None, alias="status", description="Filter by order status"
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    orders = order_service.list_orders(
        db, user=current_user, status_filter=status_filter, skip=skip, limit=limit
    )
    return [OrderResponse.model_validate(o) for o in orders]


@router.get(
    "/{order_id}",
    response_model=OrderDetailResponse,
    summary="Get order details by ID",
)
def get_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = order_service.get_order_by_id(db, order_id, current_user)
    return OrderDetailResponse.model_validate(order)


@router.patch(
    "/{order_id}/status",
    response_model=OrderDetailResponse,
    summary="Update order status (Staff/Admin or Customer cancellation)",
)
def update_status(
    order_id: str,
    status_update: OrderStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = order_service.update_order_status(
        db,
        order_id=order_id,
        new_status=status_update.status,
        actor=current_user,
        notes=status_update.notes,
    )
    return OrderDetailResponse.model_validate(order)


@router.get(
    "/{order_id}/tracking",
    response_model=OrderTrackingResponse,
    summary="Get real-time order status tracking and history",
)
def get_tracking(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = order_service.get_order_by_id(db, order_id, current_user)
    return OrderTrackingResponse(
        order_id=order.id,
        status=order.status,
        estimated_delivery_minutes=order.estimated_delivery_minutes,
        created_at=order.created_at,
        updated_at=order.updated_at,
        status_history=order.status_history,
    )
