"""
api/v1/endpoints/alerts.py — Alert rules and history endpoints.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import async_session, get_current_user
from app.models.alert import Alert, AlertRule
from app.models.user import User
from app.schemas.alert import (
    AlertResponse,
    AlertRuleCreate,
    AlertRuleResponse,
    AlertRuleUpdate,
)

router = APIRouter()


@router.get("/", response_model=List[AlertResponse])
async def list_alerts(
    db: AsyncSession = Depends(async_session),
    current_user: User = Depends(get_current_user),
):
    """Get all triggered alerts, sorted by most recent."""
    result = await db.execute(select(Alert).order_by(Alert.triggered_at.desc()))
    return result.scalars().all()


@router.get("/rules", response_model=List[AlertRuleResponse])
async def list_rules(
    db: AsyncSession = Depends(async_session),
    current_user: User = Depends(get_current_user),
):
    """Get all alert rules."""
    result = await db.execute(select(AlertRule).order_by(AlertRule.id))
    return result.scalars().all()


@router.post("/rules", response_model=AlertRuleResponse, status_code=status.HTTP_201_CREATED)
async def create_rule(
    rule_in: AlertRuleCreate,
    db: AsyncSession = Depends(async_session),
    current_user: User = Depends(get_current_user),
):
    """Create a new alert rule."""
    rule = AlertRule(**rule_in.model_dump())
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


@router.put("/rules/{rule_id}", response_model=AlertRuleResponse)
async def update_rule(
    rule_id: int,
    rule_in: AlertRuleUpdate,
    db: AsyncSession = Depends(async_session),
    current_user: User = Depends(get_current_user),
):
    """Update an alert rule."""
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    update_data = rule_in.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(rule, key, value)
        
    await db.commit()
    await db.refresh(rule)
    return rule


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule(
    rule_id: int,
    db: AsyncSession = Depends(async_session),
    current_user: User = Depends(get_current_user),
):
    """Delete an alert rule."""
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
        
    await db.delete(rule)
    await db.commit()


@router.post("/{alert_id}/resolve", response_model=AlertResponse)
async def resolve_alert(
    alert_id: int,
    db: AsyncSession = Depends(async_session),
    current_user: User = Depends(get_current_user),
):
    """Resolve an open alert."""
    from datetime import datetime, timezone
    
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
        
    if alert.status != "resolved":
        alert.status = "resolved"
        alert.resolved_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(alert)
        
    return alert
