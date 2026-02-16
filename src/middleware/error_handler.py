"""Error handling middleware and exception handlers"""
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError, HTTPException
from slowapi.errors import RateLimitExceeded
from pydantic import ValidationError
import logging

from ..exceptions import (
    CustomerNotFoundError,
    ThreadNotFoundError,
    AgentTimeoutError,
    DecisionParseError,
)

logger = logging.getLogger(__name__)


async def customer_not_found_handler(
    request: Request, exc: CustomerNotFoundError
) -> JSONResponse:
    """Handle CustomerNotFoundError"""
    logger.warning(f"Customer not found: {exc.customer_id}")
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": f"Customer not found: {exc.customer_id}"},
    )


async def thread_not_found_handler(
    request: Request, exc: ThreadNotFoundError
) -> JSONResponse:
    """Handle ThreadNotFoundError"""
    logger.warning(f"Thread not found: {exc.thread_id}")
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": f"Thread not found: {exc.thread_id}"},
    )


async def agent_timeout_handler(
    request: Request, exc: AgentTimeoutError
) -> JSONResponse:
    """Handle AgentTimeoutError"""
    logger.error(f"Agent timeout: {exc}")
    return JSONResponse(
        status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        content={
            "detail": f"Agent did not respond within {exc.timeout} seconds. Please try again."
        },
    )


async def decision_parse_error_handler(
    request: Request, exc: DecisionParseError
) -> JSONResponse:
    """Handle DecisionParseError"""
    logger.error(f"Decision parse error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Agent returned invalid decision format"},
    )


async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle Pydantic validation errors with user-friendly messages"""
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"] if loc != "body")
        message = error["msg"]
        errors.append({"field": field, "message": message})

    logger.warning(f"Validation error: {errors}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Validation error",
            "errors": errors,
        },
    )


async def http_exception_handler(
    request: Request, exc: HTTPException
) -> JSONResponse:
    """Handle HTTPException with logging"""
    if exc.status_code >= 500:
        logger.error(f"HTTP {exc.status_code}: {exc.detail}")
    else:
        logger.warning(f"HTTP {exc.status_code}: {exc.detail}")

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """Handle rate limit exceeded"""
    logger.warning(f"Rate limit exceeded for {request.client.host}")
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "detail": "Rate limit exceeded. Please try again later.",
            "retry_after": "60 seconds",
        },
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle all unhandled exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )
