"""
api/v1/router.py — Central API router aggregating all endpoint modules.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, servers, metrics, alerts, scripts, apikeys, scaling
from app.api.v1.endpoints import anomalies, teams, runbooks, vault, audit

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(servers.router, prefix="/servers", tags=["Servers"])
api_router.include_router(metrics.router, prefix="/metrics", tags=["Metrics"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["Alerts"])
api_router.include_router(scripts.router, prefix="/scripts", tags=["Scripts"])
api_router.include_router(apikeys.router, prefix="/apikeys", tags=["API Keys"])
api_router.include_router(scaling.router, prefix="/scaling", tags=["Scaling"])
api_router.include_router(anomalies.router, prefix="/anomalies", tags=["Anomalies"])
api_router.include_router(teams.router, prefix="/teams", tags=["Teams"])
api_router.include_router(runbooks.router, prefix="/runbooks", tags=["Runbooks"])
api_router.include_router(vault.router, prefix="/vault", tags=["Vault"])
api_router.include_router(audit.router, prefix="/audit-logs", tags=["Audit"])
