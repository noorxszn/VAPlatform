"""
VAPlatform API entrypoint.
"""
import logging
import time

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings

settings = get_settings()

logging.basicConfig(level=logging.INFO if not settings.DEBUG else logging.DEBUG)
logger = logging.getLogger("vaplatform")

app = FastAPI(
    title="VAPlatform API",
    description=(
        "Vulnerability Assessment Management Platform. Orchestrates approved "
        "assessment tools against allowlisted targets, normalizes findings, "
        "and gates everything behind analyst verification. Not a penetration "
        "testing or exploitation framework."
    ),
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Minimal in-memory rate limiting (per-process; swap for a Redis-backed
# limiter such as slowapi/fastapi-limiter before production deployment
# behind multiple workers) ---
_request_log: dict[str, list[float]] = {}


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window = 60.0

    history = _request_log.setdefault(client_ip, [])
    history[:] = [t for t in history if now - t < window]

    if len(history) >= settings.RATE_LIMIT_PER_MINUTE:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded. Please slow down."},
        )

    history.append(now)
    return await call_next(request)


@app.get("/api/health", tags=["health"])
async def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "environment": settings.ENVIRONMENT}


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
