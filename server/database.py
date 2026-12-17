import os
import uuid
import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.exc import IntegrityError
import bcrypt

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:////tmp/app.db")

connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_password_hash(password: str) -> str:
    pwd_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        plain_bytes = plain_password.encode("utf-8")[:72]
        hash_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(plain_bytes, hash_bytes)
    except Exception:
        return False


def init_db():
    from server import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()


def seed_data(db: Session):
    from server.models import User, MenuCategory, MenuItem, ExchangeRateCache

    # Seed regular customer user
    try:
        user = db.query(User).filter(User.email == "test@example.com").first()
        if not user:
            user = User(
                id=str(uuid.uuid4()),
                email="test@example.com",
                hashed_password=get_password_hash("testpassword"),
                full_name="Test Customer",
                role="customer",
                is_active=True,
                is_verified=True,
            )
            db.add(user)
            db.commit()
    except IntegrityError:
        db.rollback()

    # Seed admin user
    try:
        admin = db.query(User).filter(User.email == "admin@example.com").first()
        if not admin:
            admin = User(
                id=str(uuid.uuid4()),
                email="admin@example.com",
                hashed_password=get_password_hash("adminpassword"),
                full_name="Admin Manager",
                role="admin",
                is_active=True,
                is_verified=True,
            )
            db.add(admin)
            db.commit()
    except IntegrityError:
        db.rollback()

    # Seed staff user
    try:
        staff = db.query(User).filter(User.email == "staff@example.com").first()
        if not staff:
            staff = User(
                id=str(uuid.uuid4()),
                email="staff@example.com",
                hashed_password=get_password_hash("staffpassword"),
                full_name="Restaurant Staff",
                role="staff",
                is_active=True,
                is_verified=True,
            )
            db.add(staff)
            db.commit()
    except IntegrityError:
        db.rollback()

    # Seed initial menu categories & items
    categories_data = [
        {
            "name": "Appetizers",
            "description": "Starters and snacks to begin your meal",
            "display_order": 1,
            "items": [
                {
                    "name": "Garlic Bread with Cheese",
                    "description": "Toasted sourdough bread with herb butter and melted mozzarella",
                    "price": 6.99,
                    "is_available": True,
                    "preparation_time_minutes": 10,
                },
                {
                    "name": "Crispy Calamari",
                    "description": "Lightly battered squid served with house garlic aioli and lemon",
                    "price": 10.50,
                    "is_available": True,
                    "preparation_time_minutes": 12,
                },
            ],
        },
        {
            "name": "Main Courses",
            "description": "Hearty and freshly prepared signature dishes",
            "display_order": 2,
            "items": [
                {
                    "name": "Margherita Gourmet Pizza",
                    "description": "San Marzano tomato sauce, fresh mozzarella, basil, and extra virgin olive oil",
                    "price": 14.99,
                    "is_available": True,
                    "preparation_time_minutes": 20,
                },
                {
                    "name": "Classic Beef Cheeseburger",
                    "description": "Angus beef patty with cheddar cheese, lettuce, tomato, pickles, and brioche bun",
                    "price": 12.99,
                    "is_available": True,
                    "preparation_time_minutes": 15,
                },
                {
                    "name": "Creamy Fettuccine Carbonara",
                    "description": "Al dente pasta with crispy pancetta, parmesan cream sauce, and cracked black pepper",
                    "price": 15.50,
                    "is_available": True,
                    "preparation_time_minutes": 18,
                },
            ],
        },
        {
            "name": "Desserts",
            "description": "Sweet treats to finish your dining experience",
            "display_order": 3,
            "items": [
                {
                    "name": "Classic Italian Tiramisu",
                    "description": "Espresso-soaked ladyfingers with mascarpone cream and cocoa dust",
                    "price": 7.50,
                    "is_available": True,
                    "preparation_time_minutes": 5,
                },
                {
                    "name": "Molten Chocolate Lava Cake",
                    "description": "Warm chocolate cake with molten fudge center served with vanilla bean ice cream",
                    "price": 8.25,
                    "is_available": True,
                    "preparation_time_minutes": 10,
                },
            ],
        },
        {
            "name": "Beverages",
            "description": "Refreshing cold drinks and specialty hot drinks",
            "display_order": 4,
            "items": [
                {
                    "name": "Fresh Mint Lemonade",
                    "description": "Freshly squeezed lemon juice, organic cane sugar, and crushed mint leaves",
                    "price": 4.50,
                    "is_available": True,
                    "preparation_time_minutes": 5,
                },
                {
                    "name": "Iced Caramel Macchiato",
                    "description": "Espresso poured over chilled whole milk with vanilla syrup and caramel drizzle",
                    "price": 5.25,
                    "is_available": True,
                    "preparation_time_minutes": 5,
                },
            ],
        },
    ]

    for cat_data in categories_data:
        try:
            category = (
                db.query(MenuCategory)
                .filter(MenuCategory.name == cat_data["name"])
                .first()
            )
            if not category:
                category = MenuCategory(
                    id=str(uuid.uuid4()),
                    name=cat_data["name"],
                    description=cat_data["description"],
                    display_order=cat_data["display_order"],
                    is_active=True,
                )
                db.add(category)
                db.commit()
                db.refresh(category)

            for item_data in cat_data["items"]:
                existing_item = (
                    db.query(MenuItem)
                    .filter(
                        MenuItem.name == item_data["name"],
                        MenuItem.category_id == category.id,
                    )
                    .first()
                )
                if not existing_item:
                    menu_item = MenuItem(
                        id=str(uuid.uuid4()),
                        category_id=category.id,
                        name=item_data["name"],
                        description=item_data["description"],
                        price=item_data["price"],
                        is_available=item_data["is_available"],
                        preparation_time_minutes=item_data["preparation_time_minutes"],
                    )
                    db.add(menu_item)
                    db.commit()
        except IntegrityError:
            db.rollback()

    # Seed initial exchange rates cache
    try:
        cache = (
            db.query(ExchangeRateCache)
            .filter(ExchangeRateCache.base_currency == "USD")
            .first()
        )
        if not cache:
            now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
            cache = ExchangeRateCache(
                id=str(uuid.uuid4()),
                base_currency="USD",
                rates_json='{"USD": 1.0, "EUR": 0.925, "GBP": 0.79, "JPY": 155.0, "CAD": 1.36}',
                fetched_at=now,
                expires_at=now + datetime.timedelta(minutes=15),
            )
            db.add(cache)
            db.commit()
    except IntegrityError:
        db.rollback()
