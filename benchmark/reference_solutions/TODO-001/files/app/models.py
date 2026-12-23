"""Database tables and the request/response schemas built on them."""

from datetime import UTC, datetime
from enum import StrEnum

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


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TaskBase(SQLModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    completed: bool = False
    priority: Priority = Priority.MEDIUM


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
    priority: Priority | None = None
    list_id: int | None = None


class TaskRead(TaskBase):
    id: int
    list_id: int
    created_at: datetime
    updated_at: datetime
