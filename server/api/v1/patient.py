from fastapi import APIRouter, Depends
from server.dependencies.auth import require_role
from server.models import User
from server.schemas import DashboardResponse

router = APIRouter(prefix="/patient", tags=["Patient Portal"])


@router.get(
    "/portal",
    response_model=DashboardResponse,
    dependencies=[Depends(require_role(["patient"]))],
)
def get_patient_portal(
    current_user: User = Depends(require_role(["patient"])),
):
    return DashboardResponse(
        portal_type="patient_portal",
        message=f"Welcome to the Patient Portal, {current_user.name or current_user.email}",
        user=current_user,
        accessible_features=[
            "medical_history",
            "upcoming_appointments",
            "lab_results",
            "billing_summary",
        ],
    )


@router.get(
    "/dashboard",
    response_model=DashboardResponse,
    dependencies=[Depends(require_role(["patient"]))],
)
def get_patient_dashboard(
    current_user: User = Depends(require_role(["patient"])),
):
    return DashboardResponse(
        portal_type="patient_portal",
        message=f"Welcome to the Patient Portal, {current_user.name or current_user.email}",
        user=current_user,
        accessible_features=[
            "medical_history",
            "upcoming_appointments",
            "lab_results",
            "billing_summary",
        ],
    )
