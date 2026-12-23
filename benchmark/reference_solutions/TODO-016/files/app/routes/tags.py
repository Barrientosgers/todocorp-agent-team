"""Endpoints for tags."""

from fastapi import APIRouter
from sqlmodel import col, select

from app.database import SessionDep
from app.errors import ConflictError
from app.models import Tag, TagCreate, TagRead

router = APIRouter(prefix="/tags", tags=["tags"])


@router.post("", response_model=TagRead, status_code=201)
def create_tag(payload: TagCreate, session: SessionDep) -> Tag:
    if session.exec(select(Tag).where(Tag.name == payload.name)).first():
        raise ConflictError(f"Tag {payload.name} already exists.")
    tag = Tag.model_validate(payload)
    session.add(tag)
    session.commit()
    session.refresh(tag)
    return tag


@router.get("", response_model=list[TagRead])
def list_tags(session: SessionDep) -> list[Tag]:
    return list(session.exec(select(Tag).order_by(col(Tag.name))).all())
