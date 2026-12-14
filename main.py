from fastapi import FastAPI
from dotenv import load_dotenv
from db.db import create_all_tables, engine
from contextlib import asynccontextmanager
from routers import users, tasks, agents

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_all_tables()
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

app.include_router(users.router)
app.include_router(tasks.router)
app.include_router(agents.router)
