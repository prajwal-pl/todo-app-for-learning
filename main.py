from fastapi import FastAPI
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()


@app.get("/tasks")
def get_all_tasks():
    tasks = []
    return {"message": f"All tasks: {tasks}"}


@app.post("/create_task")
def create_new_task(name: str, due_date: datetime):
    return {"message": f"Created task: {name}, due: {due_date}"}


@app.put("/update_task/{task_id}")
def update_task(task_id: str, updated_name: str, updated_due_date: datetime):
    return {"message": f"Updated task: {task_id}"}


@app.delete("/delete_task/{task_id}")
def delete_task(task_id: str):
    return {"message": f"Deleted task: {task_id}"}


# def main():
#     pass


# if __name__ == "__main__":
#     main()
