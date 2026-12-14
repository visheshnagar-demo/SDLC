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
    pw_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pw_bytes, salt).decode("utf-8")


def init_db():
    from server import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()


def seed_data(db: Session):
    from server.models import User, ExchangeRateCache

    seed_users = [
        {
            "email": "test@example.com",
            "password": "testpassword",
            "role": "patient",
            "full_name": "Test Patient",
            "username": "testpatient",
            "medical_record_number": "MRN-TEST-001",
            "staff_id": None,
            "department": None,
            "mfa_enabled": False,
            "mfa_secret": None,
        },
        {
            "email": "admin@example.com",
            "password": "adminpassword",
            "role": "admin",
            "full_name": "System Administrator",
            "username": "admin",
            "medical_record_number": None,
            "staff_id": "ADMIN-001",
            "department": "Administration",
            "mfa_enabled": False,
            "mfa_secret": None,
        },
        {
            "email": "doctor@hospital.com",
            "password": "doctorpassword",
            "role": "doctor",
            "full_name": "Dr. Sarah Mitchell",
            "username": "drsarah",
            "medical_record_number": None,
            "staff_id": "DOC-101",
            "department": "Cardiology",
            "mfa_enabled": False,
            "mfa_secret": None,
        },
        {
            "email": "patient@example.com",
            "password": "patientpassword",
            "role": "patient",
            "full_name": "John Doe",
            "username": "johndoe",
            "medical_record_number": "MRN-2024-001",
            "staff_id": None,
            "department": None,
            "mfa_enabled": False,
            "mfa_secret": None,
        },
        {
            "email": "mfa.doctor@hospital.com",
            "password": "doctorpassword",
            "role": "doctor",
            "full_name": "Dr. Marcus Vance (MFA)",
            "username": "drmarcus",
            "medical_record_number": None,
            "staff_id": "DOC-202",
            "department": "Emergency Medicine",
            "mfa_enabled": True,
            "mfa_secret": "JBSWY3DPEHPK3PXP",
        },
    ]

    for u in seed_users:
        try:
            existing = db.query(User).filter(User.email == u["email"]).first()
            if not existing:
                user = User(
                    id=str(uuid.uuid4()),
                    email=u["email"],
                    username=u["username"],
                    medical_record_number=u["medical_record_number"],
                    staff_id=u["staff_id"],
                    full_name=u["full_name"],
                    department=u["department"],
                    hashed_password=get_password_hash(u["password"]),
                    role=u["role"],
                    mfa_enabled=u["mfa_enabled"],
                    mfa_secret=u["mfa_secret"],
                    is_active=True,
                    is_verified=True,
                )
                db.add(user)
                db.commit()
            else:
                # Update attributes if they exist
                if not existing.medical_record_number and u["medical_record_number"]:
                    existing.medical_record_number = u["medical_record_number"]
                if not existing.staff_id and u["staff_id"]:
                    existing.staff_id = u["staff_id"]
                if not existing.full_name and u["full_name"]:
                    existing.full_name = u["full_name"]
                if u["mfa_enabled"] and not existing.mfa_enabled:
                    existing.mfa_enabled = True
                    existing.mfa_secret = u["mfa_secret"]
                db.add(existing)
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
