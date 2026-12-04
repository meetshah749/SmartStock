from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import app.models  # noqa: F401 -- register ORM tables and relationships
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import logger
from app.database.schema import ensure_db_schema
from app.database.session import async_engine
from app.integrations.market_data.errors import ProviderUnavailable
from app.services.market_data_service import close_market_provider


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.PROJECT_NAME} backend in [{settings.ENVIRONMENT}] mode...")
    await ensure_db_schema()
    logger.info("Local schema compatibility checked; deployment migrations remain explicit.")
    try:
        yield
    finally:
        await close_market_provider()
        await async_engine.dispose()
        logger.info("Shutting down backend services...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Private financial research and virtual trading API with explicit source availability",
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS Configuration
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled %s on %s", type(exc).__name__, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred.",
            "error_type": exc.__class__.__name__,
        },
    )


app.include_router(api_router, prefix=settings.API_V1_STR)


@app.exception_handler(ProviderUnavailable)
async def provider_unavailable_handler(request: Request, exc: ProviderUnavailable):
    return JSONResponse(status_code=503, content={"detail": str(exc), "code": exc.code})


@app.get("/", include_in_schema=False)
async def root():
    return {
        "message": f"Welcome to {settings.PROJECT_NAME} API Gateway",
        "docs": "/docs",
        "health": f"{settings.API_V1_STR}/health",
    }
