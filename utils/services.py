from langchain.tools import tool
from schema import TaskCreate, TaskUpdate, TaskRead, TaskNotFound, TaskForbidden
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from db.models import Task
import uuid


async def create_task(task: TaskCreate, session: AsyncSession, user_id: uuid.UUID):
    """
    Create a new task.
    Args:
        task (TaskCreate): The task to be created.
        session (AsyncSession): The database session.
        user_id: The id of the user.

    Returns:
        Task: The created task.
    """
    new_task = Task(**task.model_dump(), user_id=user_id)
    session.add(new_task)
    await session.commit()
    await session.refresh(new_task)
    return new_task


async def read_tasks(session: AsyncSession, user_id: uuid.UUID):
    """
    Read all tasks for a user.
    Args:
        session (AsyncSession): The database session.
        user_id: The id of the user.

    Returns:
        List[Task]: The list of tasks.
    """
    tasks = await session.execute(
        select(Task).where(Task.user_id == user_id).order_by(Task.created_at.desc())
    )
    all_tasks = [row[0] for row in tasks.all()]
    return all_tasks


async def read_single_task(task_id: str, session: AsyncSession, user_id: uuid.UUID):
    """
    Read a single task by id.
    Args:
        task_id (str): The id of the task to be read.
        session (AsyncSession): The database session.
        user_id: The id of the user.

    Returns:
        Task: The task.
    """
    task = await session.get(Task, task_id)
    if not task:
        raise TaskNotFound("Missing Task")
    if task.user_id != user_id:
        raise TaskForbidden("Not authorized to access task")
    return task


async def update_task(
    task_id: str, task: TaskUpdate, session: AsyncSession, user_id: uuid.UUID
):
    """
    update the task
    Args:
        task_id (str): The id of the task to be updated.
        task (TaskUpdate): The updated task.
        session (AsyncSession): The database session.
        user_id: The id of the user.

    Returns:
        Task: The updated task.
    """
    task_to_update = await session.get(Task, task_id)
    if task_to_update is None:
        raise TaskNotFound("Task not found")
    if task_to_update.user_id != user_id:
        raise TaskForbidden("Not authorized to update task")
    update_data = task.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if value is None:
            raise TaskForbidden(f"{field} cannot be null")

    for field, value in update_data.items():
        setattr(task_to_update, field, value)

    session.add(task_to_update)
    await session.commit()
    await session.refresh(task_to_update)
    return task_to_update


async def delete_task(task_id: str, session: AsyncSession, user_id: uuid.UUID):
    """
    Delete a task by id.
    Args:
        task_id (str): The id of the task to be deleted.
        session (AsyncSession): The database session.
        user_id: The id of the user.
    """
    task_to_delete = await session.get(Task, task_id)
    if task_to_delete is None:
        raise TaskNotFound("Task not found")
    if task_to_delete.user_id != user_id:
        raise TaskForbidden("Not authorized to delete task")

    await session.delete(task_to_delete)
    await session.commit()
