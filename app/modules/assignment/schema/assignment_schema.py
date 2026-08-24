"""Assignment request/response DTOs."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AssignDoctorRequest(BaseModel):
    """POST /assignment/assign-doctor body."""

    patient_id: int = Field(ge=1)
    doctor_id: int = Field(ge=1)
    notes: Optional[str] = Field(default=None, max_length=500)


class AssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    doctor_id: int
    notes: Optional[str] = None
    is_active: bool
    assigned_at: datetime
    assigned_by: int
