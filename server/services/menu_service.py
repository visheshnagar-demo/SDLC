import uuid
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from server.models import MenuCategory, MenuItem
from server.schemas import (
    CategoryCreate,
    CategoryUpdate,
    MenuItemCreate,
    MenuItemUpdate,
)


def list_categories(
    db: Session,
    include_inactive: bool = False,
    skip: int = 0,
    limit: int = 50,
) -> list[MenuCategory]:
    query = db.query(MenuCategory)
    if not include_inactive:
        query = query.filter(MenuCategory.is_active.is_(True))
    return (
        query.order_by(MenuCategory.display_order, MenuCategory.name)
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_category_by_id(db: Session, category_id: str) -> MenuCategory:
    category = db.query(MenuCategory).filter(MenuCategory.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id '{category_id}' not found",
        )
    return category


def create_category(db: Session, data: CategoryCreate) -> MenuCategory:
    existing = db.query(MenuCategory).filter(MenuCategory.name == data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category with name '{data.name}' already exists",
        )
    category = MenuCategory(
        id=str(uuid.uuid4()),
        name=data.name,
        description=data.description,
        is_active=data.is_active,
        display_order=data.display_order,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def update_category(
    db: Session, category_id: str, data: CategoryUpdate
) -> MenuCategory:
    category = get_category_by_id(db, category_id)
    if data.name is not None and data.name != category.name:
        existing = (
            db.query(MenuCategory)
            .filter(MenuCategory.name == data.name, MenuCategory.id != category_id)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category with name '{data.name}' already exists",
            )
        category.name = data.name

    if data.description is not None:
        category.description = data.description
    if data.is_active is not None:
        category.is_active = data.is_active
    if data.display_order is not None:
        category.display_order = data.display_order

    db.commit()
    db.refresh(category)
    return category


def delete_category(db: Session, category_id: str) -> None:
    category = get_category_by_id(db, category_id)
    db.delete(category)
    db.commit()


def list_menu_items(
    db: Session,
    category_id: Optional[str] = None,
    is_available: Optional[bool] = None,
    skip: int = 0,
    limit: int = 50,
) -> list[MenuItem]:
    query = db.query(MenuItem)
    if category_id:
        query = query.filter(MenuItem.category_id == category_id)
    if is_available is not None:
        query = query.filter(MenuItem.is_available == is_available)
    return query.order_by(MenuItem.name).offset(skip).limit(limit).all()


def get_menu_item_by_id(db: Session, item_id: str) -> MenuItem:
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Menu item with id '{item_id}' not found",
        )
    return item


def create_menu_item(db: Session, data: MenuItemCreate) -> MenuItem:
    # Verify category exists and is active
    category = get_category_by_id(db, data.category_id)
    if not category.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot add item to inactive category '{category.name}'",
        )

    menu_item = MenuItem(
        id=str(uuid.uuid4()),
        category_id=data.category_id,
        name=data.name,
        description=data.description,
        price=data.price,
        is_available=data.is_available,
        image_url=data.image_url,
        preparation_time_minutes=data.preparation_time_minutes,
    )
    db.add(menu_item)
    db.commit()
    db.refresh(menu_item)
    return menu_item


def update_menu_item(db: Session, item_id: str, data: MenuItemUpdate) -> MenuItem:
    item = get_menu_item_by_id(db, item_id)

    if data.category_id is not None:
        category = get_category_by_id(db, data.category_id)
        if not category.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot assign item to inactive category '{category.name}'",
            )
        item.category_id = data.category_id

    if data.name is not None:
        item.name = data.name
    if data.description is not None:
        item.description = data.description
    if data.price is not None:
        item.price = data.price
    if data.is_available is not None:
        item.is_available = data.is_available
    if data.image_url is not None:
        item.image_url = data.image_url
    if data.preparation_time_minutes is not None:
        item.preparation_time_minutes = data.preparation_time_minutes

    db.commit()
    db.refresh(item)
    return item


def delete_menu_item(db: Session, item_id: str) -> None:
    item = get_menu_item_by_id(db, item_id)
    db.delete(item)
    db.commit()
