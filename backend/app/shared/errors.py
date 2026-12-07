"""One error envelope for the whole API (MAIN_PLAN 8.4)."""

import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("secureshield")


class AppError(Exception):
    """A business error with a stable code, a plain message and an HTTP status."""

    def __init__(self, code: str, message: str, status: int, details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details or {}


# Build the JSON body every error response uses.
def error_response(request: Request, code: str, message: str, status: int, details: dict):
    """Return the shared error envelope as a JSON response."""
    request_id = getattr(request.state, "request_id", "")
    body = {
        "error": {"code": code, "message": message, "details": details, "requestId": request_id}
    }
    return JSONResponse(status_code=status, content=body)


# Attach the request id to every request and response for tracing.
async def request_id_middleware(request: Request, call_next):
    """Set request.state.request_id and echo it in X-Request-Id."""
    request.state.request_id = uuid.uuid4().hex[:12]
    response = await call_next(request)
    response.headers["X-Request-Id"] = request.state.request_id
    return response


# Register the handlers so no error ever leaks a stack trace.
def register_error_handlers(app: FastAPI) -> None:
    """Turn AppError, validation errors, 404s and crashes into the envelope."""

    @app.exception_handler(AppError)
    async def on_app_error(request: Request, exc: AppError):
        return error_response(request, exc.code, exc.message, exc.status, exc.details)

    @app.exception_handler(RequestValidationError)
    async def on_validation_error(request: Request, exc: RequestValidationError):
        fields = [
            {"field": ".".join(str(part) for part in err["loc"][1:]), "message": err["msg"]}
            for err in exc.errors()
        ]
        return error_response(
            request,
            "VALIDATION_ERROR",
            "Please correct the highlighted fields.",
            422,
            {"fields": fields},
        )

    @app.exception_handler(StarletteHTTPException)
    async def on_http_error(request: Request, exc: StarletteHTTPException):
        code = "NOT_FOUND" if exc.status_code == 404 else "INTERNAL_ERROR"
        return error_response(
            request, code, "That page or record was not found.", exc.status_code, {}
        )

    @app.exception_handler(Exception)
    async def on_crash(request: Request, exc: Exception):
        logger.exception("unhandled error")
        return error_response(
            request, "INTERNAL_ERROR", "Something went wrong. Please try again.", 500, {}
        )
