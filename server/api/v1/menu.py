import uuid
import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status, Response
from sqlalchemy.orm import Session, selectinload
from server.database import get_db
from server.models import Category, MenuItem, User
from server.schemas import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    MenuItemCreate,
    MenuItemUpdate,
    MenuItemResponse,
    MenuAvailabilityToggle,
)
from server.security import require_roles

router = APIRouter(prefix="/menu", tags=["menu"])


# ==========================================
# CATEGORY ENDPOINTS
# ==========================================
@router.get("/categories", response_model=List[CategoryResponse])
def list_categories(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Category).options(selectinload(Category.items))
    if q:
        query = query.filter(Category.name.ilike(f"%{q}%"))
    categories = query.order_by(Category.name.asc()).offset(skip).limit(limit).all()
    return [CategoryResponse.model_validate(c) for c in categories]


@router.post(
    "/categories",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "staff")),
):
    existing = db.query(Category).filter(Category.name == payload.name.strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Category '{payload.name}' already exists",
        )

    category = Category(
        id=str(uuid.uuid4()),
        name=payload.name.strip(),
        description=payload.description,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return CategoryResponse.model_validate(category)


@router.get("/categories/{category_id}", response_model=CategoryResponse)
def get_category(category_id: str, db: Session = Depends(get_db)):
    category = (
        db.query(Category)
        .options(selectinload(Category.items))
        .filter(Category.id == category_id)
        .first()
    )
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id '{category_id}' not found",
        )
    return CategoryResponse.model_validate(category)


@router.put("/categories/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: str,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "staff")),
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id '{category_id}' not found",
        )

    if payload.name is not None:
        trimmed = payload.name.strip()
        existing = (
            db.query(Category)
            .filter(Category.name == trimmed, Category.id != category_id)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Category '{trimmed}' already exists",
            )
        category.name = trimmed

    if payload.description is not None:
        category.description = payload.description

    category.updated_at = datetime.datetime.now(datetime.timezone.utc).replace(
        tzinfo=None
    )
    db.commit()
    db.refresh(category)
    return CategoryResponse.model_validate(category)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "staff")),
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id '{category_id}' not found",
        )
    db.delete(category)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ==========================================
# MENU ITEM ENDPOINTS
# ==========================================
@router.get("/items", response_model=List[MenuItemResponse])
def list_menu_items(
    category_id: Optional[str] = Query(default=None),
    available_only: Optional[bool] = Query(default=None),
    q: Optional[str] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(MenuItem)
    if category_id:
        query = query.filter(MenuItem.category_id == category_id)
    if available_only is not None:
        query = query.filter(MenuItem.is_available == available_only)
    if q:
        query = query.filter(
            MenuItem.name.ilike(f"%{q}%") | MenuItem.description.ilike(f"%{q}%")
        )

    items = query.order_by(MenuItem.name.asc()).offset(skip).limit(limit).all()
    return [MenuItemResponse.model_validate(item) for item in items]


@router.post(
    "/items",
    response_model=MenuItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_menu_item(
    payload: MenuItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "staff")),
):
    category = db.query(Category).filter(Category.id == payload.category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id '{payload.category_id}' not found",
        )

    item = MenuItem(
        id=str(uuid.uuid4()),
        category_id=payload.category_id,
        name=payload.name.strip(),
        description=payload.description,
        price=float(payload.price),
        is_available=payload.is_available,
        image_url=payload.image_url,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return MenuItemResponse.model_validate(item)


@router.get("/items/{item_id}", response_model=MenuItemResponse)
def get_menu_item(item_id: str, db: Session = Depends(get_db)):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Menu item with id '{item_id}' not found",
        )
    return MenuItemResponse.model_validate(item)


@router.put("/items/{item_id}", response_model=MenuItemResponse)
def update_menu_item(
    item_id: str,
    payload: MenuItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "staff")),
):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Menu item with id '{item_id}' not found",
        )

    if payload.category_id is not None:
        cat = db.query(Category).filter(Category.id == payload.category_id).first()
        if not cat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Category with id '{payload.category_id}' not found",
            )
        item.category_id = payload.category_id

    if payload.name is not None:
        item.name = payload.name.strip()
    if payload.description is not None:
        item.description = payload.description
    if payload.price is not None:
        item.price = float(payload.price)
    if payload.is_available is not None:
        item.is_available = payload.is_available
    if payload.image_url is not None:
        item.image_url = payload.image_url

    item.updated_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(item)
    return MenuItemResponse.model_validate(item)


@router.patch("/items/{item_id}/availability", response_model=MenuItemResponse)
def toggle_item_availability(
    item_id: str,
    payload: MenuAvailabilityToggle,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "staff")),
):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Menu item with id '{item_id}' not found",
        )

    item.is_available = payload.is_available
    item.updated_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(item)
    return MenuItemResponse.model_validate(item)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_menu_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "staff")),
):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Menu item with id '{item_id}' not found",
        )
    db.delete(item)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ==========================================
# ROOT MENU OVERVIEW
# ==========================================
@router.get("", response_model=List[CategoryResponse])
def get_full_menu(
    available_only: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    categories = (
        db.query(Category)
        .options(selectinload(Category.items))
        .order_by(Category.name.asc())
        .all()
    )
    result = []
    for cat in categories:
        cat_dict = {
            "id": cat.id,
            "name": cat.name,
            "description": cat.description,
            "created_at": cat.created_at,
            "updated_at": cat.updated_at,
            "items": [
                MenuItemResponse.model_validate(it)
                for it in cat.items
                if not available_only or it.is_available
            ],
        }
        result.append(CategoryResponse(**cat_dict))
    return result
