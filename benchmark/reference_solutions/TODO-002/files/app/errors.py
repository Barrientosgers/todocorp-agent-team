"""Application errors and the handlers that turn them into JSON responses.

Every error response has the same shape: {"error": {"code": ..., "message": ...}}.
"""

from collections.abc import Sequence
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


def error_body(code: str, message: str) -> dict[str, dict[str, object]]:
    return {"error": {"code": code, "message": message}}


async def handle_app_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    return JSONResponse(status_code=exc.status_code, content=error_body(exc.code, exc.message))


LOCATION_PREFIXES = {"body", "query", "path", "header", "cookie"}


def describe_validation_error(errors: Sequence[Any]) -> str:
    """`<field>: <reason>` for the first error, e.g. `name: Field required`."""
    if not errors:
        return "The request is not valid."
    first = errors[0]
    location = [str(part) for part in first.get("loc", ())]
    if location and location[0] in LOCATION_PREFIXES:
        location = location[1:]
    reason = str(first.get("msg", "Invalid value"))
    return f"{'.'.join(location)}: {reason}" if location else reason


async def handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    body = error_body("validation_error", describe_validation_error(exc.errors()))
    body["error"]["details"] = jsonable_encoder(exc.errors())
    return JSONResponse(status_code=422, content=body)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
