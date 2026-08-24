"""Doctor request/response DTOs."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AddDoctorRequest(BaseModel):
    """POST /doctor/add-doctor body (admin only)."""

    user_id: int = Field(ge=1)
    specialization: str = Field(min_length=2, max_length=100)
    license_number: str = Field(min_length=3, max_length=50)
    years_experience: Optional[int] = Field(default=None, ge=0, le=80)


class DoctorUpdateRequest(BaseModel):
    """PUT /doctor/update-doctor/{doctor_id} body — partial update."""

    specialization: Optional[str] = Field(default=None, min_length=2, max_length=100)
    license_number: Optional[str] = Field(default=None, min_length=3, max_length=50)
    years_experience: Optional[int] = Field(default=None, ge=0, le=80)


class DoctorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    specialization: str
    license_number: str
    years_experience: Optional[int] = None
    created_at: datetime
