"""
main.py — FastAPI application entrypoint.
Configures CORS, rate limiting, structured logging, and includes all routes.
"""

import logging
import sys

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import func, select

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.dependencies import get_db, async_session
from app.models.server import Server
from app.models.alert import Alert
from app.models.metric import Metric

# ── Logging ──
logging.basicConfig(
    level=logging.INFO,
    format='{"time":"%(asctime)s","level":"%(levelname)s","module":"%(name)s","msg":"%(message)s"}',
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

# ── App ──
app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Middleware ──
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ──
app.include_router(api_router)


@app.get("/health")
async def health() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "app": settings.APP_NAME}


@app.get("/api/v1/dashboard/summary")
async def dashboard_summary(request: Request) -> dict:
    """Aggregated dashboard summary statistics."""
    from datetime import datetime, timedelta, timezone
    from app.core.dependencies import get_current_user_or_apikey

    async with async_session() as db:
        # Try to get user from request — simplified for dashboard
        try:
            auth = request.headers.get("authorization", "")
            api_key = request.headers.get("x-api-key", "")
            user = await get_current_user_or_apikey(
                authorization=auth if auth else None,
                x_api_key=api_key if api_key else None,
                db=db,
            )
        except Exception:
            return JSONResponse(status_code=401, content={"detail": "Unauthorized"})

        # Server counts
        total = await db.execute(
            select(func.count(Server.id)).where(Server.user_id == user.id)
        )
        servers_up = await db.execute(
            select(func.count(Server.id)).where(Server.user_id == user.id, Server.status == "up")
        )
        servers_down = await db.execute(
            select(func.count(Server.id)).where(Server.user_id == user.id, Server.status == "down")
        )

        # Active alerts
        active_alerts = await db.execute(
            select(func.count(Alert.id))
            .join(Server, Alert.server_id == Server.id)
            .where(Server.user_id == user.id, Alert.status == "open")
        )

        # Avg CPU (last 10 min)
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=10)
        avg_cpu = await db.execute(
            select(func.avg(Metric.cpu_pct))
            .join(Server, Metric.server_id == Server.id)
            .where(Server.user_id == user.id, Metric.timestamp >= cutoff)
        )

        return {
            "total_servers": total.scalar() or 0,
            "servers_up": servers_up.scalar() or 0,
            "servers_down": servers_down.scalar() or 0,
            "active_alerts": active_alerts.scalar() or 0,
            "avg_cpu": round(avg_cpu.scalar() or 0, 1),
        }
