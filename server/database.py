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
    # Truncate password to 72 bytes to avoid bcrypt limit
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8")[:72], salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8")[:72], hashed_password.encode("utf-8")
        )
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


_SEED_USERS = [
    {
        "email": "test@example.com",
        "password": "testpassword",
        "role": "user",
        "name": "Test User",
    },
    {
        "email": "admin@example.com",
        "password": "adminpassword",
        "role": "admin",
        "name": "Admin User",
    },
    {
        "email": "doctor@hospital.com",
        "password": "DoctorPass123!",
        "role": "doctor",
        "name": "Dr. Alice Smith",
    },
    {
        "email": "patient@hospital.com",
        "password": "PatientPass123!",
        "role": "patient",
        "name": "John Patient",
    },
    {
        "email": "doctor@example.com",
        "password": "testpassword",
        "role": "doctor",
        "name": "Dr. Sarah Johnson",
    },
    {
        "email": "patient@example.com",
        "password": "testpassword",
        "role": "patient",
        "name": "Robert Williams",
    },
]


def seed_data(db: Session):
    from server.models import User, ExchangeRateCache

    for u in _SEED_USERS:
        try:
            user = db.query(User).filter(User.email == u["email"]).first()
            if not user:
                user = User(
                    id=str(uuid.uuid4()),
                    email=u["email"],
                    name=u["name"],
                    hashed_password=get_password_hash(u["password"]),
                    role=u["role"],
                    is_active=True,
                    is_verified=True,
                    failed_attempts=0,
                    locked_until=None,
                )
                db.add(user)
                db.commit()
            else:
                # Ensure name, role, and flags are set
                if not user.name:
                    user.name = u["name"]
                user.is_active = True
                user.is_verified = True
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
