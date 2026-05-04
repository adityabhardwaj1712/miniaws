"""
core/rate_limit.py — Redis-backed rate limiter using slowapi.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=settings.redis_url,
    default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"],
)
