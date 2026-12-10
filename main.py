from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException
from dotenv import load_dotenv
from schema import TaskCreate, TaskUpdate
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from models import Task, User
from db import get_db_session, create_all_tables, engine
from contextlib import asynccontextmanager
from users import current_active_user, fastapi_users, auth_backend

from schema import UserCreate, UserRead, UserUpdate

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_all_tables()
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

app.include_router(
    fastapi_users.get_auth_router(auth_backend), prefix="/auth/jwt", tags=["auth"]
)

app.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
    prefix="/auth",
    tags=["auth"],
)

app.include_router(
    fastapi_users.get_reset_password_router(),
    prefix="/auth",
    tags=["auth"],
)

app.include_router(
    fastapi_users.get_verify_router(UserRead),
    prefix="/auth",
    tags=["auth"],
)

app.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
    prefix="/users",
    tags=["users"],
)


@app.get("/tasks")
async def get_all_tasks(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user=Depends(current_active_user),
):
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")

    results = await session.execute(select(Task).order_by(Task.created_at.desc()))
    tasks = [row[0] for row in results.all()]
    return {"message": f"All tasks: {tasks}"}


@app.post("/create_task", status_code=201)
async def create_new_task(
    task: TaskCreate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user=Depends(current_active_user),
):
    user_id = user.id
    if not user_id:
        raise HTTPException(status_code=404, detail="User not found")
    new_task = Task(
        name=task.name,
        description=task.description,
        due_date=task.due_date,
        user_id=user_id,
    )
    session.add(new_task)
    await session.commit()
    await session.refresh(new_task)
    return {"message": f"Created task: {new_task.name}, due: {new_task.due_date}"}


@app.put("/update_task/{task_id}")
def update_task(task_id: str, task: TaskUpdate):
    return {"message": f"Updated task: {task_id}"}


@app.get("/task/{task_id}")
def get_task_by_id(task_id: str):
    return {"message": f"Task with id: {task_id}"}


@app.delete("/delete_task/{task_id}")
def delete_task(task_id: str):
    return {"message": f"Deleted task: {task_id}"}
