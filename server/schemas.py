from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=255)
    role: str = Field(..., description="Role: 'doctor', 'patient', or 'admin'")
    medical_record_number: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=128)


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    name: str
    role: str
    medical_record_number: Optional[str] = None
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    identifier: str = Field(
        ..., description="Email or Medical Record Number", min_length=1
    )
    password: str = Field(..., min_length=1)
    role: Optional[str] = Field(
        None, description="Optional role check: 'doctor', 'patient', or 'admin'"
    )


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 3600
    user: UserResponse


class MessageResponse(BaseModel):
    message: str


class AuditLogResponse(BaseModel):
    id: str
    event_type: str
    identifier: str
    role: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DoctorDashboardResponse(BaseModel):
    doctor_id: str
    doctor_name: str
    role: str
    hospital_system: str
    active_appointments_count: int
    pending_lab_reports_count: int
    critical_alerts: list[str]


class PatientDashboardResponse(BaseModel):
    patient_id: str
    patient_name: str
    medical_record_number: Optional[str] = None
    role: str
    upcoming_appointments: list[dict]
    recent_prescriptions: list[dict]
