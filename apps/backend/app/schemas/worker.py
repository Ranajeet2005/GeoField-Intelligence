from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field
)


class WorkerCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    employee_code: str = Field(min_length=2, max_length=50)
    designation: str = Field(
        default="Field Worker",
        min_length=2,
        max_length=100
    )
    notes: str | None = None


class WorkerUpdate(BaseModel):
    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150
    )
    phone: str | None = Field(default=None, max_length=30)
    designation: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )
    status: str | None = None
    is_active: bool | None = None
    notes: str | None = None


class WorkerOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    phone: str | None
    employee_code: str
    designation: str
    status: str
    is_active: bool
    notes: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WorkerAssignmentCreate(BaseModel):
    worker_id: int
    project_id: int
    role: str = "Field Worker"


class WorkerAssignmentOut(BaseModel):
    id: int
    worker_id: int
    project_id: int
    role: str
    status: str
    assigned_at: datetime

    model_config = ConfigDict(from_attributes=True)
