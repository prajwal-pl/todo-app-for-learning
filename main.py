from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException
from dotenv import load_dotenv
from schema import TaskCreate, TaskUpdate, TaskNotFound, TaskForbidden
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from models import Task, User
from db import get_db_session, create_all_tables, engine
from contextlib import asynccontextmanager
from users import current_active_user, fastapi_users, auth_backend
from langchain.agents import create_agent
from services import (
    create_task,
    read_tasks,
    read_single_task,
    update_task as task_update,
    delete_task as task_delete,
)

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
    try:
        tasks = await read_tasks(session, user_id)
    except TaskNotFound as err:
        raise HTTPException(status_code=404, detail=str(err))
    except TaskForbidden as err:
        raise HTTPException(status_code=403, detail=str(err))
    return tasks


@app.post("/create_task", status_code=201)
async def create_new_task(
    task: TaskCreate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: User = Depends(current_active_user),
):
    user_id = user.id
    try:
        created_task = await create_task(task=task, session=session, user_id=user_id)
    except TaskNotFound as err:
        raise HTTPException(status_code=404, detail=str(err))
    except TaskForbidden as err:
        raise HTTPException(status_code=403, detail=str(err))

    return {"message": "Task created successfully", "task": created_task}


@app.put("/update_task/{task_id}", status_code=200)
async def update_task(
    task_id: str,
    task: TaskUpdate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: User = Depends(current_active_user),
):
    user_id = user.id
    try:
        updated_task = await task_update(task_id, task, session, user_id)
    except TaskNotFound as err:
        raise HTTPException(status_code=404, detail=str(err))
    except TaskForbidden as err:
        raise HTTPException(status_code=403, detail=str(err))

    return {"message": "Task updated successfully", "task": updated_task}


@app.get("/task/{task_id}", status_code=200)
async def get_task_by_id(
    task_id: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: User = Depends(current_active_user),
):
    user_id = user.id
    try:
        task = await read_single_task(task_id, session, user_id)
    except TaskNotFound as err:
        raise HTTPException(status_code=404, detail=str(err))
    except TaskForbidden as err:
        raise HTTPException(status_code=403, detail=str(err))
    return {"message": "Task retrieved successfully", "task": task}


@app.delete("/delete_task/{task_id}")
async def delete_task(
    task_id: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: User = Depends(current_active_user),
):
    user_id = user.id
    try:
        await task_delete(task_id, session, user_id)
    except TaskNotFound as err:
        raise HTTPException(status_code=404, detail=str(err))
    except TaskForbidden as err:
        raise HTTPException(status_code=403, detail=str(err))

    return {"message": f"Task with id: {task_id} has been deleted successfully"}
