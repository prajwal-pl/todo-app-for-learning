import uuid
from fastapi_users import FastAPIUsers, BaseUserManager, models, UUIDIDMixin
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy,
)
from fastapi_users.db import SQLAlchemyUserDatabase
import os
from db.models import User
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from db.db import get_db_session

SECRET = os.getenv("JWT_SECRET")
ALGORITHM = os.getenv("ALGORITHM")

if not SECRET or not ALGORITHM:
    raise RuntimeError("JWT_SECRET and ALGORITHM environment variables must be set")


async def get_users_db(session: AsyncSession = Depends(get_db_session)):
    yield SQLAlchemyUserDatabase(session, User)


class UserManager(UUIDIDMixin, BaseUserManager[User, uuid.UUID]):
    reset_password_token_secret = SECRET
    verification_token_secret = SECRET

    async def on_after_register(self, user: User, request=None):
        print(f"User {user.id} has registered.")

    async def on_after_forgot_password(self, user: User, token: str, request=None):
        print(f"User {user.id} has forgot their password. Reset token: {token}")

    async def on_after_request_verify(self, user: User, token: str, request=None):
        print(f"Verification requested for user {user.id}. Verification token: {token}")


async def get_user_manager(user_db: SQLAlchemyUserDatabase = Depends(get_users_db)):
    yield UserManager(user_db)


bearer_transport = BearerTransport(tokenUrl="users/auth/jwt/login")


def get_jwt_strategy():
    return JWTStrategy(secret=SECRET, algorithm=ALGORITHM, lifetime_seconds=3600)


auth_backend = AuthenticationBackend(
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy,
)

fastapi_users = FastAPIUsers[User, uuid.UUID](get_user_manager, [auth_backend])

current_active_user = fastapi_users.current_user(active=True)
