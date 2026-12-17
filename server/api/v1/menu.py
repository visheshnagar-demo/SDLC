from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from server.database import get_db
from server.auth import require_admin, require_staff_or_admin
from server.models import User
from server.schemas import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    CategoryDetailResponse,
    MenuItemCreate,
    MenuItemUpdate,
    MenuItemResponse,
)
from server.services import menu_service

router = APIRouter(prefix="/menu", tags=["Menu Management"])


# ==========================================
# CATEGORY ENDPOINTS
# ==========================================


@router.get(
    "/categories",
    response_model=list[CategoryResponse],
    summary="List all menu categories",
)
def get_categories(
    include_inactive: bool = Query(
        default=False, description="Include inactive categories"
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    categories = menu_service.list_categories(
        db, include_inactive=include_inactive, skip=skip, limit=limit
    )
    return [CategoryResponse.model_validate(c) for c in categories]


@router.get(
    "/categories/{category_id}",
    response_model=CategoryDetailResponse,
    summary="Get category details including menu items",
)
def get_category(category_id: str, db: Session = Depends(get_db)):
    category = menu_service.get_category_by_id(db, category_id)
    return CategoryDetailResponse.model_validate(category)


@router.post(
    "/categories",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new menu category (Staff/Admin only)",
)
def create_category(
    category_data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    category = menu_service.create_category(db, category_data)
    return CategoryResponse.model_validate(category)


@router.put(
    "/categories/{category_id}",
    response_model=CategoryResponse,
    summary="Update a menu category (Staff/Admin only)",
)
def update_category(
    category_id: str,
    category_data: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    category = menu_service.update_category(db, category_id, category_data)
    return CategoryResponse.model_validate(category)


@router.delete(
    "/categories/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a menu category (Admin only)",
)
def delete_category(
    category_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    menu_service.delete_category(db, category_id)
    return None


# ==========================================
# MENU ITEM ENDPOINTS
# ==========================================


@router.get(
    "/items",
    response_model=list[MenuItemResponse],
    summary="List all menu items with filtering",
)
def get_menu_items(
    category_id: Optional[str] = Query(
        default=None, description="Filter by category ID"
    ),
    is_available: Optional[bool] = Query(
        default=None, description="Filter by availability"
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items = menu_service.list_menu_items(
        db, category_id=category_id, is_available=is_available, skip=skip, limit=limit
    )
    return [MenuItemResponse.model_validate(item) for item in items]


@router.get(
    "/items/{item_id}",
    response_model=MenuItemResponse,
    summary="Get menu item details by ID",
)
def get_menu_item(item_id: str, db: Session = Depends(get_db)):
    item = menu_service.get_menu_item_by_id(db, item_id)
    return MenuItemResponse.model_validate(item)


@router.post(
    "/items",
    response_model=MenuItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new menu item (Staff/Admin only)",
)
def create_menu_item(
    item_data: MenuItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    item = menu_service.create_menu_item(db, item_data)
    return MenuItemResponse.model_validate(item)


@router.put(
    "/items/{item_id}",
    response_model=MenuItemResponse,
    summary="Update a menu item (Staff/Admin only)",
)
def update_menu_item(
    item_id: str,
    item_data: MenuItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    item = menu_service.update_menu_item(db, item_id, item_data)
    return MenuItemResponse.model_validate(item)


@router.delete(
    "/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a menu item (Admin only)",
)
def delete_menu_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    menu_service.delete_menu_item(db, item_id)
    return None
