"""
api/v1/endpoints/teams.py — Team RBAC management endpoints.
"""

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user_or_apikey, get_db
from app.core.rbac import require_team_role
from app.models.team import Team, TeamMember, TeamServer
from app.models.server import Server
from app.models.user import User
from app.schemas.team import (
    InviteMember, TeamCreate, TeamMemberResponse, TeamResponse, TeamUpdate, UpdateRole,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("", response_model=TeamResponse, status_code=201)
async def create_team(
    body: TeamCreate,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> TeamResponse:
    """Create a new team. Creator becomes owner."""
    # Check slug uniqueness
    existing = await db.execute(select(Team).where(Team.slug == body.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Team slug already exists")

    team = Team(name=body.name, slug=body.slug, owner_id=user.id)
    db.add(team)
    await db.commit()
    await db.refresh(team)

    # Add creator as owner member
    member = TeamMember(team_id=team.id, user_id=user.id, role="owner")
    db.add(member)
    await db.commit()
    return TeamResponse.model_validate(team)


@router.get("", response_model=List[TeamResponse])
async def list_teams(
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> List[TeamResponse]:
    """List all teams the current user belongs to."""
    result = await db.execute(
        select(Team)
        .join(TeamMember, Team.id == TeamMember.team_id)
        .where(TeamMember.user_id == user.id)
    )
    return [TeamResponse.model_validate(t) for t in result.scalars().all()]


@router.get("/{team_id}", response_model=TeamResponse)
async def get_team(
    team_id: int,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> TeamResponse:
    """Get team details. Must be a member."""
    result = await db.execute(
        select(Team)
        .join(TeamMember, Team.id == TeamMember.team_id)
        .where(Team.id == team_id, TeamMember.user_id == user.id)
    )
    team = result.scalar_one_or_none()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    return TeamResponse.model_validate(team)


@router.put("/{team_id}", response_model=TeamResponse)
async def update_team(
    team_id: int,
    body: TeamUpdate,
    _=Depends(require_team_role("admin")),
    db: AsyncSession = Depends(get_db),
) -> TeamResponse:
    """Update team name. Requires admin role."""
    result = await db.execute(select(Team).where(Team.id == team_id))
    team = result.scalar_one_or_none()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    if body.name:
        team.name = body.name
    await db.commit()
    await db.refresh(team)
    return TeamResponse.model_validate(team)


@router.get("/{team_id}/members", response_model=List[TeamMemberResponse])
async def list_members(
    team_id: int,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> List[TeamMemberResponse]:
    """List team members with roles."""
    # Verify membership
    check = await db.execute(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == user.id)
    )
    if not check.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not a team member")

    result = await db.execute(
        select(TeamMember, User.email)
        .join(User, TeamMember.user_id == User.id)
        .where(TeamMember.team_id == team_id)
    )
    members = []
    for tm, email in result.all():
        m = TeamMemberResponse.model_validate(tm)
        m.email = email
        members.append(m)
    return members


@router.post("/{team_id}/members", response_model=TeamMemberResponse, status_code=201)
async def invite_member(
    team_id: int,
    body: InviteMember,
    _=Depends(require_team_role("admin")),
    db: AsyncSession = Depends(get_db),
) -> TeamMemberResponse:
    """Invite a user to the team by email."""
    # Find user by email
    result = await db.execute(select(User).where(User.email == body.email))
    target = result.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found with that email")

    # Check already member
    existing = await db.execute(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == target.id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="User already a member")

    member = TeamMember(team_id=team_id, user_id=target.id, role=body.role)
    db.add(member)
    await db.commit()
    await db.refresh(member)
    resp = TeamMemberResponse.model_validate(member)
    resp.email = target.email
    return resp


@router.delete("/{team_id}/members/{user_id}", status_code=204)
async def remove_member(
    team_id: int,
    user_id: int,
    _=Depends(require_team_role("admin")),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Remove a member from the team."""
    result = await db.execute(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    if member.role == "owner":
        raise HTTPException(status_code=400, detail="Cannot remove team owner")
    await db.delete(member)
    await db.commit()


@router.put("/{team_id}/members/{user_id}/role")
async def update_member_role(
    team_id: int,
    user_id: int,
    body: UpdateRole,
    _=Depends(require_team_role("owner")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Update a member's role. Owner only."""
    result = await db.execute(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    member.role = body.role
    await db.commit()
    return {"status": "updated", "role": body.role}


@router.post("/{team_id}/servers/{server_id}", status_code=201)
async def add_server_to_team(
    team_id: int,
    server_id: int,
    _=Depends(require_team_role("admin")),
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Assign a server to a team."""
    # Verify server ownership
    result = await db.execute(select(Server).where(Server.id == server_id, Server.user_id == user.id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Server not found")

    existing = await db.execute(
        select(TeamServer).where(TeamServer.team_id == team_id, TeamServer.server_id == server_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Server already in team")

    ts = TeamServer(team_id=team_id, server_id=server_id)
    db.add(ts)
    await db.commit()
    return {"status": "added"}


@router.delete("/{team_id}/servers/{server_id}", status_code=204)
async def remove_server_from_team(
    team_id: int,
    server_id: int,
    _=Depends(require_team_role("admin")),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Remove a server from a team."""
    result = await db.execute(
        select(TeamServer).where(TeamServer.team_id == team_id, TeamServer.server_id == server_id)
    )
    ts = result.scalar_one_or_none()
    if not ts:
        raise HTTPException(status_code=404, detail="Server not in team")
    await db.delete(ts)
    await db.commit()
