from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import re
import time
import traceback
from uuid import uuid4

from fastapi import Depends, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
import structlog
from structlog.contextvars import bind_contextvars, clear_contextvars

from app.db import models
from app.auth import get_current_user
from app.config import CORS_ORIGINS, get_jwt_secret
from app.db.database import Base, engine
from app.logging_config import configure_logging
from app.routes.analytics import router as analytics_router
from app.routes.alerts import router as alerts_router
from app.routes.devices import router as devices_router
from app.routes.health import router as health_router
from app.routes.auth import router as auth_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

logger = structlog.get_logger("netpulse")
_REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
	configure_logging()
	get_jwt_secret()
	Base.metadata.create_all(bind=engine)
	yield


app = FastAPI(title="Network Monitoring API", lifespan=lifespan)
app.add_middleware(
	CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=False,
	allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
	clear_contextvars()
	supplied_id = request.headers.get("X-Request-ID", "")
	request_id = (
		supplied_id
		if _REQUEST_ID_PATTERN.fullmatch(supplied_id)
		else uuid4().hex
	)
	request.state.request_id = request_id
	bind_contextvars(request_id=request_id)
	started_at = time.perf_counter()
	status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

	try:
		response = await call_next(request)
		status_code = response.status_code
		response.headers["X-Request-ID"] = request_id
		response.headers["X-Content-Type-Options"] = "nosniff"
		response.headers["X-Frame-Options"] = "DENY"
		response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
		return response
	except Exception as exc:
		stack_trace = [
			{
				"file": frame.filename,
				"line": frame.lineno,
				"function": frame.name,
			}
			for frame in traceback.extract_tb(exc.__traceback__)
		]
		logger.error(
			"request_failed",
			error_type=type(exc).__name__,
			stack_trace=stack_trace,
		)
		raise
	finally:
		route = request.scope.get("route")
		path = getattr(route, "path", request.url.path)
		logger.info(
			"request_completed",
			method=request.method,
			path=path,
			status_code=status_code,
			duration_ms=round((time.perf_counter() - started_at) * 1000, 2),
		)
		clear_contextvars()


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(
	request: Request, exc: DeviceAlreadyExistsError
) -> JSONResponse:
	logger.warning(
		"domain_error",
		error_type=type(exc).__name__,
		device_id=str(exc.device_id),
	)
	return JSONResponse(
		status_code=status.HTTP_409_CONFLICT,
		content={"detail": str(exc)},
	)


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(
	request: Request, exc: DeviceNotFoundError
) -> JSONResponse:
	logger.warning(
		"domain_error",
		error_type=type(exc).__name__,
		device_id=str(exc.device_id),
	)
	return JSONResponse(
		status_code=status.HTTP_404_NOT_FOUND,
		content={"detail": str(exc)},
	)


@app.exception_handler(Exception)
async def unexpected_exception_handler(
	request: Request, exc: Exception
) -> PlainTextResponse:
	response = PlainTextResponse("Internal Server Error", status_code=500)
	response.headers["X-Request-ID"] = request.state.request_id
	response.headers["X-Content-Type-Options"] = "nosniff"
	response.headers["X-Frame-Options"] = "DENY"
	response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
	return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
	if request.url.path == "/auth/login":
		return JSONResponse(status_code=422, content={"detail": "Invalid login request"})
	return await request_validation_exception_handler(request, exc)


app.include_router(auth_router)
app.include_router(devices_router, dependencies=[Depends(get_current_user)])
app.include_router(alerts_router, dependencies=[Depends(get_current_user)])
app.include_router(health_router)
app.include_router(analytics_router, dependencies=[Depends(get_current_user)])