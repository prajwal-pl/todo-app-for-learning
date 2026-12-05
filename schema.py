from pydantic import BaseModel, EmailStr
from datetime import datetime


class PublicUser(BaseModel):
    id: str
    name: str
    email: EmailStr


class TaskCreate(BaseModel):
    name: str
    description: str
    user_id: str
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
