from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from server.database import get_db
from server.models import User
from server.routers.auth import require_role
from server.schemas import (
    DoctorDashboardResponse,
    PatientDashboardResponse,
    UserResponse,
)

doctor_router = APIRouter(prefix="/api/v1/doctor", tags=["Doctor Portal"])
patient_router = APIRouter(prefix="/api/v1/patient", tags=["Patient Portal"])


@doctor_router.get(
    "/dashboard", response_model=DoctorDashboardResponse, status_code=status.HTTP_200_OK
)
def get_doctor_dashboard(current_doctor: User = Depends(require_role("doctor"))):
    return DoctorDashboardResponse(
        doctor_id=current_doctor.id,
        doctor_name=current_doctor.name,
        role=current_doctor.role,
        hospital_system="MedCore Enterprise",
        active_appointments_count=8,
        pending_lab_reports_count=3,
        critical_alerts=["Patient MRN-10002 has high blood pressure telemetry"],
    )


@doctor_router.get(
    "/patients", response_model=List[UserResponse], status_code=status.HTTP_200_OK
)
def list_doctor_patients(
    skip: int = 0,
    limit: int = 100,
    current_doctor: User = Depends(require_role("doctor")),
    db: Session = Depends(get_db),
):
    patients = (
        db.query(User)
        .filter(User.role == "patient")
        .order_by(User.created_at)
        .offset(skip)
        .limit(limit)
        .all()
    )
    return patients


@patient_router.get(
    "/dashboard",
    response_model=PatientDashboardResponse,
    status_code=status.HTTP_200_OK,
)
def get_patient_dashboard(current_patient: User = Depends(require_role("patient"))):
    return PatientDashboardResponse(
        patient_id=current_patient.id,
        patient_name=current_patient.name,
        medical_record_number=current_patient.medical_record_number,
        role=current_patient.role,
        upcoming_appointments=[
            {
                "id": "apt-101",
                "doctor": "Dr. Sarah Mitchell",
                "specialty": "Cardiology",
                "date": "2026-12-20T10:00:00Z",
                "status": "CONFIRMED",
            }
        ],
        recent_prescriptions=[
            {
                "id": "rx-201",
                "medication": "Amoxicillin 500mg",
                "dosage": "1 tablet twice daily",
                "prescribed_by": "Dr. Sarah Mitchell",
            }
        ],
    )
