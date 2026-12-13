from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime
from fastapi_users import schemas
import uuid


class UserRead(schemas.BaseUser[uuid.UUID]):
    name: str


class UserCreate(schemas.BaseUserCreate):
    name: str = Field(max_length=32)


class UserUpdate(schemas.BaseUserUpdate):
    name: str | None = Field(default=None, max_length=32)

    @field_validator("name")
    @classmethod
    def reject_null_name(cls, value):
        if value is None:
            raise ValueError("name cannot be null")
        return value


class TaskCreate(BaseModel):
    name: str = Field(max_length=64)
    description: str = Field(max_length=256)
    due_date: datetime


class TaskRead(BaseModel):
    id: str
    name: str
    description: str
    due_date: datetime
    completed: bool
    created_at: datetime


class TaskUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=64)
    description: str | None = Field(default=None, max_length=256)
    completed: bool | None = None

    @field_validator("name", "description", "completed")
    @classmethod
    def reject_all_none(cls, value):
        if value is None:
            raise ValueError(
                "At least one of name, description or completed must be provided"
            )
        return value


class TaskNotFound(Exception):
    pass


class TaskForbidden(Exception):
    pass
