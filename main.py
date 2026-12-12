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

from schema import UserCreate, UserRead, UserUpdate, TaskRead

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


@app.get("/tasks", response_model=list[TaskRead])
async def get_all_tasks(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: User = Depends(current_active_user),
):
    user_id = user.id
    if not user_id:
        raise HTTPException(status_code=404, detail="User not found")

    results = await session.execute(
        select(Task).where(Task.user_id == user_id).order_by(Task.created_at.desc())
    )
    tasks = [row[0] for row in results.all()]
    return tasks


@app.post("/create_task", status_code=201)
async def create_new_task(
    task: TaskCreate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: User = Depends(current_active_user),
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
    return {"message": "Task created successfully", "task": new_task}


@app.put("/update_task/{task_id}")
async def update_task(
    task_id: str,
    task: TaskUpdate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: User = Depends(current_active_user),
):
    user_id = user.id
    if not user_id:
        raise HTTPException(status_code=404, detail="User not found")
    task_to_update = await session.get(Task, task_id)
    if not task_to_update:
        raise HTTPException(status_code=404, detail="Task not found")
    if task_to_update.user_id != user_id:
        raise HTTPException(
            status_code=403, detail="Not authorized to update this task"
        )
    update_data = task.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if value is None:
            raise HTTPException(status_code=422, detail=f"{field} cannot be null")

    for key, value in update_data.items():
        setattr(task_to_update, key, value)

    await session.commit()
    await session.refresh(task_to_update)
    return {"message": "Task updated successfully", "task": task_to_update}


@app.get("/task/{task_id}")
async def get_task_by_id(
    task_id: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: User = Depends(current_active_user),
):
    user_id = user.id
    if not user_id:
        raise HTTPException(status_code=404, detail="User not found")
    task = await session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.user_id != user_id:
        raise HTTPException(
            status_code=403, detail="Not authorized to access this task"
        )
    return {"message": "Task retrieved successfully", "task": task}


@app.delete("/delete_task/{task_id}")
async def delete_task(
    task_id: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: User = Depends(current_active_user),
):
    user_id = user.id
    if not user_id:
        raise HTTPException(status_code=404, detail="User not found")
    task_to_delete = await session.get(Task, task_id)
    if not task_to_delete:
        raise HTTPException(status_code=404, detail="Task not found")
    if task_to_delete.user_id != user_id:
        raise HTTPException(
            status_code=403, detail="Not authorized to delete this task"
        )
    await session.delete(task_to_delete)
    await session.commit()

    return {"message": f"Task with id: {task_id} has been deleted successfully"}
