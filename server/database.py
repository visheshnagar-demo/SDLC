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
    truncated = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(truncated, salt).decode("utf-8")


def init_db():
    from server import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()


def seed_data(db: Session):
    from server.models import User, Category, MenuItem, ExchangeRateCache

    # Seed regular customer user
    try:
        user = db.query(User).filter(User.email == "test@example.com").first()
        if not user:
            user = User(
                id=str(uuid.uuid4()),
                email="test@example.com",
                hashed_password=get_password_hash("testpassword"),
                role="customer",
                is_active=True,
                is_verified=True,
            )
            db.add(user)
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
                role="staff",
                is_active=True,
                is_verified=True,
            )
            db.add(staff)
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
                role="admin",
                is_active=True,
                is_verified=True,
            )
            db.add(admin)
            db.commit()
    except IntegrityError:
        db.rollback()

    # Seed sample categories and menu items
    try:
        cat_pizzas = db.query(Category).filter(Category.name == "Pizzas").first()
        if not cat_pizzas:
            cat_pizzas = Category(
                id=str(uuid.uuid4()),
                name="Pizzas",
                description="Artisanal stone-baked Italian pizzas",
            )
            db.add(cat_pizzas)
            db.commit()
            db.refresh(cat_pizzas)

            item1 = MenuItem(
                id=str(uuid.uuid4()),
                category_id=cat_pizzas.id,
                name="Margherita Pizza",
                description="Classic tomato sauce, fresh mozzarella, basil, and extra virgin olive oil",
                price=12.99,
                is_available=True,
                image_url="https://images.unsplash.com/photo-1574071318508-1cdbab80d002",
            )
            item2 = MenuItem(
                id=str(uuid.uuid4()),
                category_id=cat_pizzas.id,
                name="Pepperoni Supreme",
                description="Spicy pepperoni, mozzarella, tomato sauce, and crushed red pepper",
                price=14.99,
                is_available=True,
                image_url="https://images.unsplash.com/photo-1628840042765-356cda07504e",
            )
            db.add_all([item1, item2])
            db.commit()
    except IntegrityError:
        db.rollback()

    try:
        cat_drinks = db.query(Category).filter(Category.name == "Beverages").first()
        if not cat_drinks:
            cat_drinks = Category(
                id=str(uuid.uuid4()),
                name="Beverages",
                description="Cold and hot refreshing drinks",
            )
            db.add(cat_drinks)
            db.commit()
            db.refresh(cat_drinks)

            item3 = MenuItem(
                id=str(uuid.uuid4()),
                category_id=cat_drinks.id,
                name="Iced Lemonade",
                description="Freshly squeezed lemons, pure cane sugar, and mint",
                price=3.99,
                is_available=True,
                image_url="https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd",
            )
            db.add(item3)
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
