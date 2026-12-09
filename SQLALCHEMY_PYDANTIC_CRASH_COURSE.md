# SQLAlchemy and Pydantic: a crash course for this todo project

This guide assumes you know basic Python classes and functions but are new to databases in FastAPI. Read it in order once, then use the signature reference and exercises when you work on the app.

**Project snapshot (December 9, 2026):** This guide describes the code currently in `db.py`, `models.py`, `schema.py`, and `main.py`. Code blocks marked **example** or **proposed** are teaching material; they are not already implemented in the project. The installed versions when this was written were SQLAlchemy 2.1.10, Pydantic 2.14.4, and FastAPI 0.165.1.

## 1. The whole picture in one minute

An HTTP request is JSON and a database stores rows. Your Python endpoint needs a reliable way to move between them:

```text
client JSON
   │
   ▼
FastAPI parses request → Pydantic validates input → endpoint function
                                                │
                                                ▼
                                     SQLAlchemy Session
                                                │
                                                ▼
                                      SQLAlchemy Engine
                                                │
                                                ▼
                                      driver → database

database row → SQLAlchemy object → Pydantic response model → JSON response
```

| Piece | Its job | In this project |
| --- | --- | --- |
| Database | Persist rows between requests and restarts | Not configured yet |
| Driver | Speak the database's protocol | An async driver is still needed |
| SQLAlchemy engine | Manage connections and send SQL through the driver | `engine` in `db.py` |
| SQLAlchemy model | Define a Python class mapped to a table | `User`, `Task` in `models.py` |
| SQLAlchemy session | Track objects and run queries in a transaction | `SessionLocal`, `get_db_session` in `db.py` |
| Pydantic model | Validate incoming data and shape outgoing data | Classes in `schema.py` |
| FastAPI endpoint | Connect HTTP to application logic | Functions in `main.py` |

**Why have both SQLAlchemy and Pydantic?** They solve different problems. A SQLAlchemy `Task` is a *persistence object*: it knows which table and columns it maps to and can participate in queries. A Pydantic `TaskCreate` is an *API contract*: it checks what a client is allowed and required to send. A Pydantic `TaskRead` describes what clients may see. Keeping the two separate lets you avoid accepting database-managed fields such as `id` from clients or accidentally returning internal fields such as `User.password`.

Neither library replaces the database. SQLAlchemy does not automatically create a database server. Pydantic does not store anything.

## 2. Tiny relational database primer

Imagine a library app with `authors` and `books` tables:

```text
authors                         books
id (primary key)                id (primary key)
name                            title
                                author_id (foreign key → authors.id)
```

One author can have many books. `books.author_id` stores the link. A **primary key** identifies one row; a **foreign key** points to a row in another table. A **constraint** such as `NOT NULL` or `UNIQUE` is enforced by the database, even if code forgets to validate it.

SQL is the language for reading and changing rows:

```sql
SELECT * FROM books WHERE id = 7;
INSERT INTO books (title, author_id) VALUES ('Dune', 2);
UPDATE books SET title = 'New title' WHERE id = 7;
DELETE FROM books WHERE id = 7;
```

SQLAlchemy builds and runs these statements from Python. It is useful to learn the corresponding SQL because it makes ORM behavior much less mysterious.

## 3. Pydantic first: data at the HTTP boundary

**Example, separate from this project:**

```python
from pydantic import BaseModel, Field, ValidationError

class BookInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    author_id: int
    pages: int = Field(gt=0)

book = BookInput.model_validate(
    {"title": "Dune", "author_id": 2, "pages": "412"}
)
print(book.pages)        # 412, now an int
print(book.model_dump()) # a Python dict
```

`BaseModel` supplies validation and serialization methods. `BookInput(...)` or `BookInput.model_validate(data)` checks incoming values. Pydantic may convert compatible values, such as `"412"` to `412`; it rejects invalid ones with a `ValidationError`. FastAPI catches request validation errors and returns HTTP 422 with field details. `Field(...)` adds rules beyond a Python type hint. If you need to reject coercion, investigate Pydantic's strict mode.

### Required, nullable, and omittable are different

```python
from pydantic import BaseModel

class Example(BaseModel):
    name: str               # required; cannot be None
    nickname: str | None     # required; may be None
    note: str | None = None  # may be omitted; may be None
    copies: int = 1         # may be omitted; defaults to 1
```

In Pydantic v2, `| None` does **not** make a field omittable. The default (`= None`) does. This matters in this project's `TaskUpdate`: `name: str | None` still requires the client to include `name`, even if its value is `null`.

### Separate input, output, and patch shapes

```python
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class BookCreate(BaseModel):
    title: str
    author_id: int

class BookRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author_id: int
    created_at: datetime

class BookPatch(BaseModel):
    title: str | None = None
```

The client sends `BookCreate`. The server creates `id` and `created_at`, then returns `BookRead`. `from_attributes=True` tells Pydantic it may read attributes from an ORM object, such as `book.title`, rather than requiring a dictionary. `BookRead.model_validate(orm_book)` then creates a response model. FastAPI can also do this through `response_model=BookRead` on a route.

For a partial update, distinguish **omitted** from **explicitly null**:

```python
patch = BookPatch.model_validate({"title": "New title"})
print(patch.model_dump(exclude_unset=True))  # {'title': 'New title'}

patch = BookPatch.model_validate({})
print(patch.model_dump(exclude_unset=True))  # {}

patch = BookPatch.model_validate({"title": None})
print(patch.model_dump(exclude_unset=True))  # {'title': None}
```

If the database column does not allow `NULL`, an endpoint should reject an explicit `None` before assigning it. `exclude_unset=True` removes omitted fields; it does **not** remove explicitly supplied nulls. `model_dump()` normally returns a Python dictionary. For JSON-compatible values, use `model_dump(mode="json")`; FastAPI handles JSON response serialization for endpoint returns.

In this project, `schema.py` defines `TaskCreate`, `TaskRead`, `TaskUpdate`, and `PublicUser`. `TaskRead` currently lacks `from_attributes=True`, so directly validating a SQLAlchemy `Task` with it is not ready yet. `TaskUpdate` includes an `id` even though the route already has `{task_id}`; normally the path owns the identity and the body contains only fields to change.

## 4. SQLAlchemy models: Python classes mapped to tables

**Example, separate from this project:**

```python
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class Author(Base):
    __tablename__ = "authors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    books: Mapped[list["Book"]] = relationship(back_populates="author")

class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    author_id: Mapped[int] = mapped_column(ForeignKey("authors.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    author: Mapped[Author] = relationship(back_populates="books")
```

Read the important lines literally:

- `class Base(DeclarativeBase)` creates a shared ORM registry and `Base.metadata`, which holds table descriptions.
- `class Book(Base)` registers a mapped class; `__tablename__` names the SQL table.
- `id: Mapped[int]` says the Python attribute is an ORM-managed integer. `mapped_column(primary_key=True)` makes it the row identifier.
- `String(120)` chooses a SQL column type and length. `Mapped[str]` describes its Python value. SQLAlchemy infers non-nullability from `Mapped[str]` in ordinary annotated declarative mappings; `Mapped[str | None]` ordinarily allows `NULL`.
- `ForeignKey("authors.id")` is the database-level link. `relationship(back_populates=...)` gives convenient Python navigation: `book.author` and `author.books`. A relationship does not create the foreign key column for you.
- `default=lambda: ...` supplies a Python-side value when SQLAlchemy inserts a row. `default=datetime.now(...)` would evaluate immediately at import time, so use a callable. A `server_default` is different: the database supplies it.

**Python types and SQL types are different.** Write `Mapped[datetime]`, because the value in Python is a `datetime`. Use `DateTime(timezone=True)` inside `mapped_column(...)` to specify its SQL column type. The same distinction applies to `Mapped[str]` versus `String(120)`.

Defining a model only describes a table. It does not create one in the database. `Base.metadata.create_all(...)` creates missing tables for a learning project; schema migrations such as Alembic are needed when an existing table must evolve. `create_all` does not upgrade an existing table to match every model edit.

### The equivalent changes for `Task`

The project's `Task.user` relationship needs a column like this:

```python
from sqlalchemy import ForeignKey

user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
user: Mapped["User"] = relationship(back_populates="tasks")
```

Its `due_date` should use `Mapped[datetime]`, not `Mapped[DateTime]`. Its `created_at` and `updated_at` now use `Mapped[datetime]`, but `updated_at` has only an insert default; it will not automatically change on updates without extra configuration or explicit endpoint logic. `id` is a string primary key with no generator, so inserts need to supply one. Decide whether `description` is required or nullable and make both the ORM and Pydantic definitions agree.

## 5. Engine, driver, session, and transaction

These names sound similar but have different lifetimes:

```text
one application process
  └─ one engine (connection pool)
       ├─ session for request A → transaction A
       ├─ session for request B → transaction B
       └─ session for request C → transaction C
```

The **driver** does the actual database I/O. An async SQLite URL uses `aiosqlite`; an async PostgreSQL URL commonly uses `asyncpg`. The **engine** owns connection setup and pooling. Creating an engine does not mean a successful database connection has already been made; actual I/O happens when a connection is acquired. A **session** is a workspace for queries and ORM objects. A **transaction** groups changes: commit makes them durable; rollback discards uncommitted changes. Use a fresh session for each request, and do not share one `AsyncSession` among concurrent tasks.

Here is a clear `db.py` pattern, **proposed for learning**:

```python
import os
from collections.abc import AsyncGenerator
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

load_dotenv()
database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("Set DATABASE_URL before starting the app")

engine = create_async_engine(database_url, echo=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session
```

`create_async_engine(url, echo=True)` creates an async engine; `echo=True` logs SQL for learning, though production logs may need a quieter setting. `async_sessionmaker(engine, expire_on_commit=False)` creates a **factory**, not a session. Calling `SessionLocal()` makes one session. `expire_on_commit=False` lets already-loaded attributes remain accessible after a commit; it does not automatically load missing relationships or new server values.

`async with SessionLocal() as session` closes the session at the end of the dependency. `yield session` hands it to FastAPI's dependency system; FastAPI resumes the dependency afterward so the context manager can clean up. The type `AsyncGenerator[AsyncSession, None]` says this async function yields an `AsyncSession`; the second type describes values that could be sent back into the generator, which are not used here. The dependency manages **lifetime**; it does not automatically commit your write. The endpoint or a transaction context must choose when to commit. Uncommitted work is rolled back when its connection is cleaned up.

For this repository's async setup, install both SQLAlchemy's asyncio extra and an async driver. SQLAlchemy 2.1 does not install `greenlet` by default, and its asyncio extension needs that extra:

```bash
uv add "sqlalchemy[asyncio]" aiosqlite
```

Then a local `.env` can contain:

```dotenv
DATABASE_URL=sqlite+aiosqlite:///./todo.db
```

The URL means: `sqlite` dialect, `aiosqlite` driver, local file `./todo.db`. For PostgreSQL, install `asyncpg` and use a URL beginning `postgresql+asyncpg://`. Keep real credentials in `.env` or your deployment environment, not committed source. This project's `.gitignore` excludes `.env`.

**SQLite note:** Foreign key constraints may need `PRAGMA foreign_keys=ON` per connection to be enforced. PostgreSQL enforces them normally. A declared `ForeignKey` still tells SQLAlchemy how mapped relationships connect, even when SQLite constraint enforcement is off.

For a small learning app, create tables after importing model classes:

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from db import engine
from models import Base  # importing models also registers User and Task

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()

app = FastAPI(lifespan=lifespan)
```

`engine.begin()` opens a connection and transaction. `run_sync(...)` lets SQLAlchemy run its synchronous metadata method through the async connection. Do this for learning or initial setup; use migrations for later schema changes and deployment. Avoid `drop_all()` in a real data store, since it deletes tables and their data.

## 6. How queries work

**Example, assuming the `Book` model and an async session:**

```python
from sqlalchemy import select

statement = select(Book).where(Book.author_id == 2).order_by(Book.id)
result = await session.execute(statement)
books = result.scalars().all()
```

`select(Book)` builds a SQL statement; it does not run it. `.where(...)` adds a filter. `Book.author_id == 2` builds a SQL comparison; it does not evaluate every Python book. `await session.execute(statement)` performs database I/O and returns a `Result`. `result.scalars()` extracts the `Book` objects from result rows; `.all()` turns them into a list. SQLAlchemy sends filter values as bound parameters rather than manually concatenating SQL strings.

For a primary key lookup, use `book = await session.get(Book, 7)`. It returns one mapped object or `None`. For a scalar query, `result = await session.scalars(select(Book))` is a shorter form. Only await the I/O method; `session.add(book)`, `result.scalars()`, and `.all()` are ordinary synchronous calls.

### Write lifecycle

```python
book = Book(title="Dune", author_id=2)
session.add(book)          # stage the object in the session
await session.flush()      # send pending INSERT; still uncommitted
await session.commit()     # make transaction durable
await session.refresh(book)  # explicitly reload DB-generated values if needed
```

`flush()` emits pending SQL inside the current transaction; other transactions generally cannot rely on seeing it yet. `commit()` flushes pending work and commits. `refresh()` queries the database again for the object's values. `rollback()` cancels pending changes after a failed transaction. For updates, load an object, assign attributes, and commit; SQLAlchemy tracks changes. For deletes, `await session.delete(book)` and then commit. With an async session, `delete` is awaitable, even though `add` is not.

## 7. How FastAPI joins the pieces

FastAPI inspects endpoint signatures. It treats a Pydantic model parameter as a request body, a name appearing in the route path as a path parameter, and `Depends(...)` as an instruction to obtain a value from another callable.

```python
from typing import Annotated
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

SessionDep = Annotated[AsyncSession, Depends(get_db_session)]

@app.get("/books/{book_id}", response_model=BookRead)
async def get_book(book_id: int, session: SessionDep):
    book = await session.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return book
```

Read `Annotated[AsyncSession, Depends(get_db_session)]` as: “this parameter is an `AsyncSession`; FastAPI should obtain it by running `get_db_session`.” Pass the **function** `get_db_session`, without parentheses. `Depends(get_db_session())` would call it yourself at import time and is wrong here. `session: SessionDep` is just a short alias for the longer annotation. A normal direct call to `get_book(...)` does not activate FastAPI dependency injection; FastAPI does that only when it handles a request.

The request `GET /books/7` sets `book_id=7`. FastAPI validates it as an integer. It then runs the dependency to obtain `session`, calls the endpoint, validates/filters the returned ORM object using `BookRead`, converts it to JSON, and closes the session. `response_model` also documents the response in `/docs`. Avoid response fields that trigger an unloaded ORM relationship: async lazy loading can require hidden I/O and fail during serialization. Query or eagerly load what the response needs.

### A complete small endpoint pair

This is **teaching code** for the `Book` model above, not code already present in `main.py`:

```python
from fastapi import HTTPException
from sqlalchemy import select

@app.post("/books", response_model=BookRead, status_code=201)
async def create_book(data: BookCreate, session: SessionDep):
    author = await session.get(Author, data.author_id)
    if author is None:
        raise HTTPException(status_code=404, detail="Author not found")

    book = Book(title=data.title, author_id=data.author_id)
    session.add(book)
    await session.commit()
    await session.refresh(book)
    return book

@app.get("/books", response_model=list[BookRead])
async def list_books(session: SessionDep):
    result = await session.scalars(select(Book).order_by(Book.id))
    return result.all()
```

`data` is a validated Pydantic object. `Book(...)` creates an ORM object. `session.add` stages it. `commit` stores it. `refresh` makes database values available for the response. The `response_model` converts each ORM object to the public shape. This example assumes `Author` rows already exist and that `BookRead` has `from_attributes=True`.

For a partial update, the core pattern is:

```python
changes = patch.model_dump(exclude_unset=True)
if "title" in changes:
    if changes["title"] is None:
        raise HTTPException(status_code=422, detail="title cannot be null")
    book.title = changes["title"]
await session.commit()
```

For a delete, load by primary key, return 404 if absent, `await session.delete(book)`, then `await session.commit()`. Return a suitable status such as 204 if the endpoint has no response body. Each operation uses the session injected for that request.

## 8. Translate that back to this repository

| File | Current job | Current gap |
| --- | --- | --- |
| `db.py` | Loads `.env`, creates engine and session factory, yields a session | URL is currently empty; async packages are missing; unused `MetaData` import |
| `models.py` | Declares `User` and `Task` tables | `Task.due_date` annotation is wrong; `Task` lacks `user_id` foreign key; string IDs need values |
| `schema.py` | Declares API request/response shapes | `TaskUpdate` fields are still required; `TaskRead` needs attribute reading for ORM responses |
| `main.py` | Declares HTTP routes | `/tasks` runs a select but returns a formatted message; other routes are placeholders; no table setup |

At this snapshot, the app does **not** successfully serve database-backed tasks. `models.py` still fails on `Task.due_date: Mapped[DateTime]`. The current environment also lacks SQLAlchemy's async support dependency and a driver. Even after those are installed, an empty `DATABASE_URL` prevents engine setup. The `/tasks` query is a real query shape now, but the result is formatted into a message rather than returned as structured task data.

Suggested order to make the app work when you are ready to implement it:

1. Choose SQLite for learning or PostgreSQL if that is your actual target; install the matching async packages and set `DATABASE_URL`.
2. Fix all ORM Python type annotations, add `Task.user_id` with `ForeignKey("users.id")`, and decide how IDs are generated.
3. Create initial tables for local learning; add migrations before changing real stored schemas.
4. Adjust Pydantic create/read/update models so their fields match the intended API. Keep the response free of password data.
5. Make each endpoint inject a session, query or modify ORM objects, commit writes, and return objects through a response model.
6. Exercise create → list → get → update → delete via `/docs` and verify data survives an application restart.

## 9. Signature and syntax cheat sheet

| Syntax | Meaning |
| --- | --- |
| `class Task(Base)` | Define a mapped ORM class registered with `Base` |
| `__tablename__ = "tasks"` | Name its database table |
| `name: Mapped[str] = mapped_column(String(64))` | ORM string attribute backed by a SQL string column |
| `id: Mapped[int] = mapped_column(primary_key=True)` | Row identity column |
| `ForeignKey("users.id")` | SQL column references the `users.id` column |
| `relationship(back_populates="tasks")` | Python navigation paired with a reverse relationship |
| `class TaskCreate(BaseModel)` | Pydantic validation and serialization class |
| `Field(min_length=1)` | Add a Pydantic validation rule |
| `str | None = None` | A field may be omitted or supplied as null |
| `model_validate(value)` | Build a validated Pydantic object |
| `model_dump(exclude_unset=True)` | Dictionary of only explicitly supplied fields |
| `create_async_engine(url)` | Configure an async engine and connection pool |
| `async_sessionmaker(engine)` | Build a callable factory for sessions |
| `async with SessionLocal() as session` | Create and close one async session |
| `yield session` | Supply the session to FastAPI, then resume cleanup |
| `Depends(get_db_session)` | Ask FastAPI to call that dependency |
| `select(Task).where(Task.id == task_id)` | Build a filtered SELECT statement |
| `await session.execute(statement)` | Send statement to database, get a result |
| `result.scalars().all()` | Extract mapped objects into a list |
| `await session.get(Task, task_id)` | Load by primary key or get `None` |
| `session.add(task)` | Stage a new ORM object |
| `await session.commit()` | Save this transaction |
| `await session.refresh(task)` | Reload current database values |
| `await session.delete(task)` | Stage deletion of an ORM object |
| `response_model=TaskRead` | Validate, filter, serialize, and document output |

## 10. Common confusions to remember

- **`Mapped[str]` versus `String(64)`:** Python-side value type versus database column type.
- **`BaseModel` versus `DeclarativeBase`:** API data model versus database table mapping.
- **Engine versus session:** Shared connection infrastructure versus one unit of request work.
- **Relationship versus foreign key:** Python navigation versus the actual link in stored rows.
- **`select(...)` versus `execute(...)`:** Build a statement versus run it.
- **`add(...)` versus `commit()`:** Stage a change versus make it durable.
- **`flush()` versus `commit()`:** Send SQL inside an open transaction versus finish that transaction.
- **`None` versus omitted:** Pydantic `str | None` permits null, but `= None` makes a field omittable.
- **Async function versus every call inside it:** Await operations that perform async I/O; `session.add`, `select`, and `result.scalars().all()` are synchronous methods.
- **Model file versus table:** A class definition does not create or migrate a physical table.

## 11. Practice exercises

Try these in order. They are deliberately small enough to check in `/docs` or a Python REPL.

1. Predict whether each `Example` payload in section 3 validates: `{}`, `{"name": "A", "nickname": null}`, and `{"name": "A", "nickname": "B"}`. Explain why.
2. Draw the SQL tables implied by `Author` and `Book`. Identify the primary keys and foreign key.
3. Write `select(Book).where(Book.author_id == 2)` and explain which line actually contacts the database.
4. Add a `BookPatch` endpoint. Show why `{}` must leave the title unchanged and `{"title": null}` needs a decision.
5. Apply the same reasoning to `Task`: where should `user_id` live, how should `TaskRead` be returned, and which fields should the client be allowed to send?
6. After wiring the todo app, create a task, restart the server, and retrieve it. This verifies persistence rather than just returning a success message.

## Further reading and research sources

These are the primary docs used to check the behavior described above:

- [SQLAlchemy 2.1 ORM quick start](https://docs.sqlalchemy.org/en/21/orm/quickstart.html): mapped classes, relationships, sessions, and queries.
- [SQLAlchemy 2.1 async I/O](https://docs.sqlalchemy.org/en/21/orm/extensions/asyncio.html): async engine/session, dependencies, concurrency, and `run_sync`.
- [SQLAlchemy 2.1 ORM SELECT guide](https://docs.sqlalchemy.org/en/21/orm/queryguide/select.html): `select`, `execute`, results, and scalars.
- [Pydantic models](https://pydantic.dev/docs/validation/latest/concepts/models/): validation and `from_attributes` for ORM objects.
- [Pydantic fields](https://pydantic.dev/docs/validation/latest/concepts/fields/): required fields, defaults, and constraints.
- [Pydantic serialization](https://pydantic.dev/docs/validation/latest/concepts/serialization/): `model_dump` and `exclude_unset`.
- [FastAPI dependencies with `yield`](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/): request-scoped setup and cleanup.
- [FastAPI response models](https://fastapi.tiangolo.com/tutorial/response-model/): output validation, filtering, and API documentation.
