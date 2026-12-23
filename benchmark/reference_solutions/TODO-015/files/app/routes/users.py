"""Endpoints for user accounts and signing in."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlmodel import select

from app.database import SessionDep
from app.errors import ConflictError, UnauthorizedError
from app.models import AuthToken, LoginRequest, TokenResponse, User, UserCreate, UserRead
from app.security import (
    DUMMY_PASSWORD_HASH,
    hash_password,
    hash_token,
    new_token,
    verify_password,
)

users_router = APIRouter(prefix="/users", tags=["users"])
auth_router = APIRouter(prefix="/auth", tags=["auth"])


def get_current_user(
    session: SessionDep, authorization: Annotated[str | None, Header()] = None
) -> User:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise UnauthorizedError("Missing or invalid access token.")
    record = session.get(AuthToken, hash_token(token))
    user = session.get(User, record.user_id) if record else None
    if user is None:
        raise UnauthorizedError("Missing or invalid access token.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


@users_router.post("", response_model=UserRead, status_code=201)
def create_user(payload: UserCreate, session: SessionDep) -> User:
    if session.exec(select(User).where(User.username == payload.username)).first():
        raise ConflictError(f"Username {payload.username} is already taken.")
    user = User(username=payload.username, password_hash=hash_password(payload.password))
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@users_router.get("/me", response_model=UserRead)
def get_me(user: CurrentUser) -> User:
    return user


@auth_router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: SessionDep) -> TokenResponse:
    user = session.exec(select(User).where(User.username == payload.username)).first()
    stored = user.password_hash if user else DUMMY_PASSWORD_HASH
    if not verify_password(payload.password, stored) or user is None or user.id is None:
        raise UnauthorizedError("Invalid username or password.")
    token = new_token()
    session.add(AuthToken(token_hash=hash_token(token), user_id=user.id))
    session.commit()
    return TokenResponse(access_token=token)
