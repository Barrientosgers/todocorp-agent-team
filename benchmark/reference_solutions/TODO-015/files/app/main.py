"""Application factory and the ASGI app that uvicorn serves."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import __version__
from app.config import get_settings
from app.database import init_db, make_engine
from app.errors import register_error_handlers
from app.routes import health, lists, tasks, users


def create_app(database_url: str | None = None) -> FastAPI:
    engine = make_engine(database_url or get_settings().database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        init_db(engine)
        yield

    app = FastAPI(title="TodoCorp API", version=__version__, lifespan=lifespan)
    app.state.engine = engine
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(lists.router)
    app.include_router(tasks.router)
    app.include_router(users.users_router)
    app.include_router(users.auth_router)
    return app


app = create_app()
