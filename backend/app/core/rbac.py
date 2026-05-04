"""
core/rbac.py — Multi-team RBAC middleware and permission checks.
"""

import logging
from typing import List, Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user_or_apikey, get_db
from app.models.team import Team, TeamMember, TeamServer
from app.models.user import User

logger = logging.getLogger(__name__)

# Role hierarchy: owner > admin > member > viewer
ROLE_HIERARCHY = {"owner": 4, "admin": 3, "member": 2, "viewer": 1}
ACTION_REQUIRED_ROLE = {
    "read": "viewer",
    "write": "member",
    "execute": "member",
    "delete": "admin",
    "manage": "owner",
}


async def get_user_teams(db: AsyncSession, user_id: int) -> List[dict]:
    """Get all teams a user belongs to with their roles."""
    result = await db.execute(
        select(Team, TeamMember.role)
        .join(TeamMember, Team.id == TeamMember.team_id)
        .where(TeamMember.user_id == user_id)
    )
    return [{"team": t, "role": r} for t, r in result.all()]


async def can_access_server(db: AsyncSession, user_id: int, server_id: int) -> bool:
    """Check if a user can access a server (owns it or has team access)."""
    from app.models.server import Server

    # Direct ownership
    result = await db.execute(
        select(Server).where(Server.id == server_id, Server.user_id == user_id)
    )
    if result.scalar_one_or_none():
        return True

    # Team access
    result = await db.execute(
        select(TeamServer)
        .join(TeamMember, TeamServer.team_id == TeamMember.team_id)
        .where(TeamServer.server_id == server_id, TeamMember.user_id == user_id)
    )
    return result.scalar_one_or_none() is not None


async def get_team_context(
    x_team_id: Optional[str] = Header(None),
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> Optional[Team]:
    """
    Extract team context from X-Team-ID header.
    Validates user is a member of the team.
    Returns None if no team header provided.
    """
    if not x_team_id:
        return None

    try:
        team_id = int(x_team_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid X-Team-ID header")

    result = await db.execute(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == user.id,
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=403, detail="Not a member of this team")

    result = await db.execute(select(Team).where(Team.id == team_id))
    return result.scalar_one_or_none()


def require_team_role(min_role: str = "member"):
    """
    FastAPI dependency factory — requires minimum team role.
    Usage: Depends(require_team_role("admin"))
    """
    async def checker(
        x_team_id: Optional[str] = Header(None),
        user: User = Depends(get_current_user_or_apikey),
        db: AsyncSession = Depends(get_db),
    ):
        if not x_team_id:
            raise HTTPException(status_code=400, detail="X-Team-ID header required")

        try:
            team_id = int(x_team_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid X-Team-ID")

        result = await db.execute(
            select(TeamMember).where(
                TeamMember.team_id == team_id,
                TeamMember.user_id == user.id,
            )
        )
        member = result.scalar_one_or_none()
        if not member:
            raise HTTPException(status_code=403, detail="Not a member of this team")

        if ROLE_HIERARCHY.get(member.role, 0) < ROLE_HIERARCHY.get(min_role, 0):
            raise HTTPException(
                status_code=403,
                detail=f"Requires {min_role} role, you have {member.role}",
            )

        return member

    return checker
