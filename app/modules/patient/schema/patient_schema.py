"""Patient request/response DTOs."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _validate_phone(phone: str) -> str:
    digits = sum(char.isdigit() for char in phone)
    if not 7 <= digits <= 15:
        raise ValueError("phone must contain 7-15 digits (spaces/+/- allowed)")
    return phone.strip()


class CreatePatientRequest(BaseModel):
    """POST /patient/create-patient body."""

    name: str = Field(min_length=1, max_length=100)
    age: int = Field(ge=0, le=150)
    dob: date
    phone: str = Field(min_length=7, max_length=20)
    address: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("dob")
    @classmethod
    def check_dob_not_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("dob cannot be in the future")
        return value

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str) -> str:
        return _validate_phone(value)


class PatientUpdateRequest(BaseModel):
    """PUT /patient/update-patient/{patient_id} body — partial update."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    age: Optional[int] = Field(default=None, ge=0, le=150)
    dob: Optional[date] = None
    phone: Optional[str] = Field(default=None, min_length=7, max_length=20)
    address: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("dob")
    @classmethod
    def check_dob_not_future(cls, value: Optional[date]) -> Optional[date]:
        if value is not None and value > date.today():
            raise ValueError("dob cannot be in the future")
        return value

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: Optional[str]) -> Optional[str]:
        return None if value is None else _validate_phone(value)


class PatientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    age: int
    dob: date
    phone: str
    address: Optional[str] = None
    description: Optional[str] = None
    is_active: bool
    created_by: int
    created_at: datetime
