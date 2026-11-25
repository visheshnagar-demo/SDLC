from fastapi import APIRouter, Depends
from server.dependencies.auth import require_role
from server.models import User
from server.schemas import DashboardResponse

router = APIRouter(prefix="/doctor", tags=["Doctor Portal"])


@router.get(
    "/dashboard",
    response_model=DashboardResponse,
    dependencies=[Depends(require_role(["doctor"]))],
)
def get_doctor_dashboard(
    current_user: User = Depends(require_role(["doctor"])),
):
    return DashboardResponse(
        portal_type="doctor_dashboard",
        message=f"Welcome to the Doctor Dashboard, {current_user.name or current_user.email}",
        user=current_user,
        accessible_features=[
            "patient_records",
            "appointment_schedule",
            "clinical_notes",
            "prescription_management",
        ],
    )
