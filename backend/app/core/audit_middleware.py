"""
core/audit_middleware.py — Immutable audit log middleware.
Logs every mutating request (POST/PUT/PATCH/DELETE) automatically.
"""

import logging
import uuid
from datetime import datetime, timezone

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.dependencies import async_session
from app.models.audit_log import AuditLog

logger = logging.getLogger(__name__)

# Map HTTP methods to audit actions
METHOD_ACTION_MAP = {
    "POST": "create",
    "PUT": "update",
    "PATCH": "update",
    "DELETE": "delete",
}


def _extract_resource_info(path: str) -> tuple:
    """Extract resource_type and resource_id from URL path."""
    parts = [p for p in path.strip("/").split("/") if p]
    # Skip api/v1 prefix
    if len(parts) >= 2 and parts[0] == "api" and parts[1] == "v1":
        parts = parts[2:]

    resource_type = parts[0] if parts else "unknown"
    resource_id = None
    if len(parts) >= 2:
        try:
            resource_id = int(parts[1])
        except ValueError:
            pass

    return resource_type, resource_id


class AuditMiddleware(BaseHTTPMiddleware):
    """Middleware that logs all mutating API requests to audit_logs table."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Only log mutating methods
        if request.method not in METHOD_ACTION_MAP:
            return await call_next(request)

        # Skip health checks
        if request.url.path in ("/health", "/docs", "/redoc", "/openapi.json"):
            return await call_next(request)

        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)

        # Only log successful mutations (2xx)
        if 200 <= response.status_code < 300:
            try:
                action = METHOD_ACTION_MAP[request.method]
                resource_type, resource_id = _extract_resource_info(request.url.path)

                # Extract user_id from auth header (best effort)
                user_id = None
                try:
                    from app.core.security import decode_token
                    auth = request.headers.get("authorization", "")
                    if auth.startswith("Bearer "):
                        payload = decode_token(auth.split(" ", 1)[1])
                        if payload:
                            user_id = int(payload.get("sub", 0))
                except Exception:
                    pass

                async with async_session() as db:
                    log = AuditLog(
                        user_id=user_id,
                        team_id=None,
                        action=action,
                        resource_type=resource_type,
                        resource_id=resource_id,
                        ip_address=request.client.host if request.client else None,
                        user_agent=request.headers.get("user-agent", "")[:500],
                        request_id=request_id,
                        changes={"path": request.url.path, "method": request.method},
                        timestamp=datetime.now(timezone.utc),
                    )
                    db.add(log)
                    await db.commit()
            except Exception as e:
                logger.error("Audit log failed: %s", e)

        return response
