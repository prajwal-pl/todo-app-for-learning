from fastapi import APIRouter, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from schema import TaskRead, TaskCreate, TaskUpdate, TaskForbidden, TaskNotFound
from db.db import get_db_session
from fastapi import Depends
from typing import Annotated
from db.models import User
from users import current_active_user
from utils.services import (
    read_tasks,
    read_single_task,
    delete_task as task_delete,
    update_task as task_update,
    create_task,
)

router = APIRouter(
    prefix="/tasks",
    tags=["tasks"],
    responses={404: {"description": "Not found"}},
)


@router.get("/", response_model=list[TaskRead])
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


@router.post("/create", status_code=201)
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


@router.put("/update/{task_id}", status_code=200)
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


@router.get("/{task_id}", status_code=200)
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


@router.delete("/delete/{task_id}")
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
