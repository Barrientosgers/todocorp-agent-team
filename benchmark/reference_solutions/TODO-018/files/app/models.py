"""Database tables and the request/response schemas built on them."""

from datetime import UTC, datetime
from typing import Literal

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


SummaryStatus = Literal["empty", "done", "not_started", "in_progress"]


class OldestTask(SQLModel):
    id: int
    title: str


class ListSummary(SQLModel):
    list_id: int
    total: int
    completed: int
    open: int
    percent_complete: float
    oldest_open_task: OldestTask | None
    status: SummaryStatus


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
