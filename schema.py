from pydantic import BaseModel, EmailStr
from datetime import datetime
from fastapi_users import schemas
import uuid


class UserRead(schemas.BaseUser[uuid.UUID]):
    pass


class UserCreate(schemas.BaseUserCreate):
    pass


class UserUpdate(schemas.BaseUserUpdate):
    pass


class TaskCreate(BaseModel):
    name: str
    description: str
    due_date: datetime


class TaskRead(BaseModel):
    id: str
    name: str
    description: str
    due_date: datetime
    completed: bool
    created_at: datetime


class TaskUpdate(BaseModel):
    id: str
    name: str | None
    description: str | None
    completed: bool | None
