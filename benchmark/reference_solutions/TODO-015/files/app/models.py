"""Database tables and the request/response schemas built on them."""

import re
from datetime import UTC, datetime

from pydantic import field_validator
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(UTC)


# --- Lists ---------------------------------------------------------------


class TaskListBase(SQLModel):
    name: str = Field(min_length=1, max_length=100)


class TaskList(TaskListBase, table=True):
    __tablename__ = "task_lists"

    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)


class TaskListCreate(TaskListBase):
    pass


class TaskListUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)


class TaskListRead(TaskListBase):
    id: int
    created_at: datetime


class TaskListWithCounts(TaskListRead):
    task_count: int
    open_count: int


# --- Tasks ---------------------------------------------------------------


class TaskBase(SQLModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    completed: bool = False


class Task(TaskBase, table=True):
    __tablename__ = "tasks"

    id: int | None = Field(default=None, primary_key=True)
    list_id: int = Field(foreign_key="task_lists.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class TaskCreate(TaskBase):
    list_id: int


class TaskUpdate(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    completed: bool | None = None
    list_id: int | None = None


class TaskRead(TaskBase):
    id: int
    list_id: int
    created_at: datetime
    updated_at: datetime


# --- Users ---------------------------------------------------------------


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    password_hash: str
    created_at: datetime = Field(default_factory=utcnow)


class AuthToken(SQLModel, table=True):
    __tablename__ = "auth_tokens"

    token_hash: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)


USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_]+")


class UserCreate(SQLModel):
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=200)

    @field_validator("username")
    @classmethod
    def username_uses_allowed_characters(cls, value: str) -> str:
        if not USERNAME_PATTERN.fullmatch(value):
            raise ValueError("may contain only letters, digits and underscores")
        return value


class UserRead(SQLModel):
    id: int
    username: str


class LoginRequest(SQLModel):
    username: str
    password: str


class TokenResponse(SQLModel):
    access_token: str
    token_type: str = "bearer"
