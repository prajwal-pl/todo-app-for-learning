from langchain.tools import tool, ToolRuntime
from dataclasses import dataclass
import utils.services as services
from schema import TaskCreate, TaskRead, TaskUpdate
import uuid
from db.db import SessionLocal
from db.models import Task


@dataclass
class AgentContext:
    user_id: uuid.UUID


@tool
async def create_task_tool(task: TaskCreate, runtime: ToolRuntime[AgentContext]):
    """
    Create a new task.
    Args:
        task (TaskCreate): The task to be created.
        runtime (ToolRuntime): The tool runtime.
    """
    async with SessionLocal() as session:
        created = await services.create_task(
            session=session, task=task, user_id=runtime.context.user_id
        )
        return TaskCreate.model_validate(created, from_attributes=True).model_dump(
            mode="json"
        )


@tool
async def read_single_task_tool(task_id: str, runtime: ToolRuntime[AgentContext]):
    """
    Read a single task using task_id
    Args:
        task_id (str): The id of the task to be read.
        runtime (ToolRuntime): The tool runtime.
    """
    async with SessionLocal() as session:
        task = await services.read_single_task(
            session=session, task_id=task_id, user_id=runtime.context.user_id
        )
        return TaskRead.model_validate(task, from_attributes=True).model_dump(
            mode="json"
        )


@tool
async def read_all_tasks_tool(runtime: ToolRuntime[AgentContext]):
    """
    Read all tasks
    Args:
        runtime (ToolRuntime): The tool runtime.
    """
    async with SessionLocal() as session:
        tasks = await services.read_tasks(
            session=session, user_id=runtime.context.user_id
        )
        return [
            TaskRead.model_validate(task, from_attributes=True).model_dump(mode="json")
            for task in tasks
        ]


@tool
async def update_task_tool(
    task_id: str, task: TaskUpdate, runtime: ToolRuntime[AgentContext]
):
    """
    Update task by using task_id
    Args:
        task_id (str): The id of the task to be updated.
        runtime (ToolRuntime): The tool runtime.
    """
    async with SessionLocal() as session:
        updated = await services.update_task(
            session=session, task=task, task_id=task_id, user_id=runtime.context.user_id
        )
        return TaskRead.model_validate(updated, from_attributes=True).model_dump(
            mode="json"
        )


@tool
async def delete_task_tool(task_id: str, runtime: ToolRuntime[AgentContext]):
    """
    Delete task by using task_id
    Args:
        task_id (str): The id of the task to be deleted.
        runtime (ToolRuntime): The tool runtime.
    """
    async with SessionLocal() as session:
        deleted = await services.delete_task(
            session=session, task_id=task_id, user_id=runtime.context.user_id
        )
        return TaskRead.model_validate(deleted, from_attributes=True).model_dump(
            mode="json"
        )
