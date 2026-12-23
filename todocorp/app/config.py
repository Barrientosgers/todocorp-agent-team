"""Application settings, read from environment variables."""

import os
from dataclasses import dataclass

DEFAULT_DATABASE_URL = "sqlite:///./todocorp.db"


@dataclass(frozen=True)
class Settings:
    database_url: str


def get_settings() -> Settings:
    return Settings(database_url=os.environ.get("TODOCORP_DATABASE_URL", DEFAULT_DATABASE_URL))
