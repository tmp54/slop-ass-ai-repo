"""One error shape for every failure: {"error": {"code", "message", "details"}}."""

import logging
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response

from app.state_machine import ForbiddenActor, InvalidTransition
from handoff_ai import AIPipelineError

log = logging.getLogger(__name__)


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status, self.code, self.message = status, code, message


def _response(status: int, code: str, message: str, details: object = None) -> JSONResponse:
    body = {'error': {'code': code, 'message': message, 'details': jsonable_encoder(details)}}
    return JSONResponse(status_code=status, content=body)


async def catch_unexpected(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    """Middleware for errors no handler below expects. main.py adds it inside CORS: Starlette's own plain-text 500
    carries no CORS header, so the browser hides it and the app reports the backend as unreachable."""
    try:
        return await call_next(request)
    except Exception:
        log.exception('Unexpected error on %s %s', request.method, request.url.path)
        return _response(500, 'internal_error', 'Unexpected server error')


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api(_: Request, exc: ApiError) -> JSONResponse:
        return _response(exc.status, exc.code, exc.message)

    @app.exception_handler(ForbiddenActor)
    async def _forbidden(_: Request, exc: ForbiddenActor) -> JSONResponse:
        return _response(403, 'forbidden_role', str(exc))

    @app.exception_handler(InvalidTransition)
    async def _invalid(_: Request, exc: InvalidTransition) -> JSONResponse:
        return _response(409, 'invalid_transition', str(exc))

    @app.exception_handler(AIPipelineError)
    async def _ai(request: Request, exc: AIPipelineError) -> JSONResponse:
        # The reason can name a missing key or carry the model's raw output: keep it in the log, not in the response
        log.warning('AI pipeline failed on %s %s: %s', request.method, request.url.path, exc)
        return _response(502, 'ai_unavailable', 'The AI service could not complete the request')

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Pydantic echoes the rejected value as `input`; drop it so a refused password never comes back in a response.
        details = [{k: v for k, v in e.items() if k != 'input'} for e in exc.errors()]
        return _response(422, 'validation_error', 'Request validation failed', details)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = 'not_found' if exc.status_code == 404 else 'http_error'
        return _response(exc.status_code, code, str(exc.detail))
