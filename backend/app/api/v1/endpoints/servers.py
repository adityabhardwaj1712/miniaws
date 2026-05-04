"""
api/v1/endpoints/servers.py — Server management CRUD + ping.
"""

import asyncio
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_current_user_or_apikey, get_db
from app.models.server import Server
from app.models.user import User
from app.schemas.server import ServerCreate, ServerResponse, ServerUpdate

logger = logging.getLogger(__name__)
router = APIRouter()


def _encrypt_ssh_key(key: str) -> str:
    """Encrypt an SSH private key using Fernet for at-rest storage."""
    from cryptography.fernet import Fernet
    if not settings.FERNET_KEY:
        raise HTTPException(status_code=500, detail="FERNET_KEY not configured")
    f = Fernet(settings.FERNET_KEY.encode())
    return f.encrypt(key.encode()).decode()


@router.get("", response_model=List[ServerResponse])
async def list_servers(
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> List[ServerResponse]:
    """List all servers belonging to the current user."""
    result = await db.execute(
        select(Server).where(Server.user_id == user.id).order_by(Server.created_at.desc())
    )
    return [ServerResponse.model_validate(s) for s in result.scalars().all()]


@router.post("", response_model=ServerResponse, status_code=201)
async def create_server(
    body: ServerCreate,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> ServerResponse:
    """Add a new server to monitoring."""
    server = Server(
        user_id=user.id,
        name=body.name,
        ip=body.ip,
        port=body.port,
        connection_type=body.connection_type,
        ssh_user=body.ssh_user,
        ssh_key_encrypted=_encrypt_ssh_key(body.ssh_key) if body.ssh_key else None,
        tags=body.tags or {},
    )
    db.add(server)
    await db.commit()
    await db.refresh(server)
    logger.info("Server created: %s (%s)", server.name, server.ip)
    return ServerResponse.model_validate(server)


@router.get("/{server_id}", response_model=ServerResponse)
async def get_server(
    server_id: int,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> ServerResponse:
    """Get a specific server by ID."""
    result = await db.execute(
        select(Server).where(Server.id == server_id, Server.user_id == user.id)
    )
    server = result.scalar_one_or_none()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    return ServerResponse.model_validate(server)


@router.put("/{server_id}", response_model=ServerResponse)
async def update_server(
    server_id: int,
    body: ServerUpdate,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> ServerResponse:
    """Update a server's configuration."""
    result = await db.execute(
        select(Server).where(Server.id == server_id, Server.user_id == user.id)
    )
    server = result.scalar_one_or_none()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    update_data = body.model_dump(exclude_unset=True)
    if "ssh_key" in update_data and update_data["ssh_key"]:
        update_data["ssh_key_encrypted"] = _encrypt_ssh_key(update_data.pop("ssh_key"))
    else:
        update_data.pop("ssh_key", None)

    for field, value in update_data.items():
        setattr(server, field, value)

    await db.commit()
    await db.refresh(server)
    return ServerResponse.model_validate(server)


@router.delete("/{server_id}", status_code=204)
async def delete_server(
    server_id: int,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Remove a server from monitoring."""
    result = await db.execute(
        select(Server).where(Server.id == server_id, Server.user_id == user.id)
    )
    server = result.scalar_one_or_none()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    await db.delete(server)
    await db.commit()


@router.post("/{server_id}/ping")
async def ping_server(
    server_id: int,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Ping a server to check if it is reachable."""
    result = await db.execute(
        select(Server).where(Server.id == server_id, Server.user_id == user.id)
    )
    server = result.scalar_one_or_none()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    # Async TCP connect check
    try:
        _, writer = await asyncio.wait_for(
            asyncio.open_connection(server.ip, server.port), timeout=5
        )
        writer.close()
        await writer.wait_closed()
        server.status = "up"
    except Exception:
        server.status = "down"

    await db.commit()
    return {"server_id": server.id, "status": server.status}
