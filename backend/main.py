"""
FastAPI application entry point for Intelligent Invoice Processing POC.

Purpose:
- Configure CORS for Fiori frontend
- Register routers under /api/v1
- Provide health and OpenAPI docs endpoints
- Add request logging, response-time header, and exception handlers
- Use async startup/shutdown lifecycle handlers

Notes:
- Routers are imported from backend.api.routes.*
- This file uses type hints and async functions throughout
- Loguru is used for structured logging
- TODO: Add authentication/authorization middleware for production
"""

from __future__ import annotations

import time
import traceback
from typing import Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse
from loguru import logger

# Ensure the project root is on PYTHONPATH so "from backend..." imports work
# when running scripts directly (e.g., `python backend/main.py`) as well as
# when using the package form (`python -m backend.main`).
import sys
from pathlib import Path
try:
    from backend.config import Settings, get_settings
except Exception:
    project_root = Path(__file__).resolve().parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from backend.config import Settings, get_settings

# Import routers (these modules are part of the POC and implemented in backend/api/routes)
try:
    from backend.api.routes.receipt_routes import router as receipt_router
    from backend.api.routes.invoice_routes import router as invoice_router
    from backend.api.routes.po_routes import router as po_router
except Exception:  # pragma: no cover - routers may not exist yet during scaffolding
    receipt_router = None  # type: ignore
    invoice_router = None  # type: ignore
    po_router = None  # type: ignore

settings: Settings = get_settings()

def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application instance.
    """
    app = FastAPI(
        title=settings.APP_NAME,
        debug=settings.DEBUG,
        version=settings.VERSION,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )

    # CORS - allow Fiori frontend origins for local dev and any additional allowed origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Middleware: request logging and response time header
    @app.middleware("http")
    async def add_process_time_header(request: Request, call_next: Callable):
        start_time = time.time()
        try:
            response: Response = await call_next(request)
        except Exception as exc:  # capture unhandled exceptions to log them uniformly
            logger.exception("Unhandled exception during request processing")
            raise
        process_time = (time.time() - start_time) * 1000.0
        response.headers["X-Process-Time-ms"] = f"{process_time:.2f}"
        logger.info(
            "{method} {path} completed_in={ms:.2f} status_code={status}",
            method=request.method,
            path=request.url.path,
            ms=process_time,
            status=response.status_code,
        )
        return response

    # Exception handlers
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        logger.warning("HTTP error: {} - {}", exc.status_code, exc.detail)
        return JSONResponse({"error": exc.detail, "status_code": exc.status_code}, status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        logger.warning("Validation error for request %s: %s", request.url.path, exc.errors())
        return JSONResponse({"error": "Validation error", "details": exc.errors()}, status_code=422)

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        tb = traceback.format_exc()
        logger.error("Unhandled exception: %s\n%s", exc, tb)
        return JSONResponse({"error": "Internal server error"}, status_code=500)

    # Lifespan events
    @app.on_event("startup")
    async def on_startup():
        logger.info("Starting {app} (debug={debug})", app=settings.APP_NAME, debug=settings.DEBUG)
        # TODO: initialize DB connections, background tasks, agents
        # Example: await init_db()
        pass

    @app.on_event("shutdown")
    async def on_shutdown():
        logger.info("Shutting down {app}", app=settings.APP_NAME)
        # TODO: close DB connections, flush logs, stop background tasks
        pass

    # Include routers under /api/v1 if available
    api_prefix = "/api/v1"
    if receipt_router is not None:
        app.include_router(receipt_router, prefix=api_prefix)
    if invoice_router is not None:
        app.include_router(invoice_router, prefix=api_prefix)
    if po_router is not None:
        app.include_router(po_router, prefix=api_prefix)

    # Health check endpoint
    @app.get("/health", tags=["health"])
    async def health():
        """
        Simple health check endpoint.
        """
        return {"status": "ok", "service": settings.APP_NAME, "version": settings.VERSION}

    return app


app = create_app()

if __name__ == "__main__":  # pragma: no cover - run only when invoked directly
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)