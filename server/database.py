import os
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hospital.db")
connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from server import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


_SEED_USERS = [
    {
        "email": "test@example.com",
        "password": "testpassword",
        "name": "Test User",
        "role": "patient",
        "medical_record_number": "MRN-10001",
    },
    {
        "email": "admin@example.com",
        "password": "adminpassword",
        "name": "System Administrator",
        "role": "admin",
        "medical_record_number": "ADM-00001",
    },
    {
        "email": "doctor@hospital.com",
        "password": "doctorpassword",
        "name": "Dr. Sarah Mitchell",
        "role": "doctor",
        "medical_record_number": "DOC-20001",
    },
    {
        "email": "patient@hospital.com",
        "password": "patientpassword",
        "name": "John Doe",
        "role": "patient",
        "medical_record_number": "MRN-10002",
    },
    {
        "email": "doctor@example.com",
        "password": "doctorpassword",
        "name": "Dr. Alex House",
        "role": "doctor",
        "medical_record_number": "DOC-20002",
    },
]


def seed_data(db):
    from server.models import User
    from server.security import get_password_hash

    for u in _SEED_USERS:
        existing = db.query(User).filter(User.email == u["email"]).first()
        if existing:
            continue
        user = User(
            email=u["email"],
            name=u["name"],
            hashed_password=get_password_hash(u["password"]),
            role=u["role"],
            medical_record_number=u["medical_record_number"],
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
