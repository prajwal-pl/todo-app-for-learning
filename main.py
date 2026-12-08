from fastapi import Depends, FastAPI
from datetime import datetime
from dotenv import load_dotenv
from schema import TaskCreate, TaskUpdate

from db import engine, get_db_session, SessionLocal

load_dotenv()

app = FastAPI()


@app.get("/tasks")
async def get_all_tasks(session=Depends(get_db_session)):
    tasks = await session.execute()
    return {"message": f"All tasks: {tasks}"}


@app.post("/create_task")
def create_new_task(task: TaskCreate):
    return {"message": f"Created task: {task.name}, due: {task.due_date}"}


@app.put("/update_task/{task_id}")
def update_task(task_id: str, task: TaskUpdate):
    return {"message": f"Updated task: {task_id}"}


@app.get("/task/{task_id}")
def get_task_by_id(task_id: str):
    return {"message": f"Task with id: {task_id}"}


@app.delete("/delete_task/{task_id}")
def delete_task(task_id: str):
    return {"message": f"Deleted task: {task_id}"}
