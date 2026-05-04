"""
api/v1/endpoints/vault.py — Secrets vault CRUD + decryption endpoints.
"""

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user_or_apikey, get_db
from app.models.vault import Vault, Secret, SecretVersion
from app.models.user import User
from app.schemas.vault import VaultCreate, VaultResponse, SecretCreate, SecretResponse, SecretValueResponse
from app.services.vault_service import encrypt_secret, decrypt_secret

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=List[VaultResponse])
async def list_vaults(user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Vault).where(Vault.user_id == user.id))
    return [VaultResponse.model_validate(v) for v in result.scalars().all()]


@router.post("", response_model=VaultResponse, status_code=201)
async def create_vault(body: VaultCreate, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    vault = Vault(name=body.name, user_id=user.id, team_id=body.team_id)
    db.add(vault)
    await db.commit()
    await db.refresh(vault)
    return VaultResponse.model_validate(vault)


@router.delete("/{vault_id}", status_code=204)
async def delete_vault(vault_id: int, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Vault).where(Vault.id == vault_id, Vault.user_id == user.id))
    vault = result.scalar_one_or_none()
    if not vault: raise HTTPException(status_code=404, detail="Vault not found")
    await db.delete(vault)
    await db.commit()


@router.get("/{vault_id}/secrets", response_model=List[SecretResponse])
async def list_secrets(vault_id: int, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Vault).where(Vault.id == vault_id, Vault.user_id == user.id))
    if not result.scalar_one_or_none(): raise HTTPException(status_code=404, detail="Vault not found")
    result = await db.execute(select(Secret).where(Secret.vault_id == vault_id))
    return [SecretResponse.model_validate(s) for s in result.scalars().all()]


@router.post("/{vault_id}/secrets", response_model=SecretResponse, status_code=201)
async def create_secret(vault_id: int, body: SecretCreate, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Vault).where(Vault.id == vault_id, Vault.user_id == user.id))
    if not result.scalar_one_or_none(): raise HTTPException(status_code=404, detail="Vault not found")
    encrypted = encrypt_secret(body.value)
    secret = Secret(vault_id=vault_id, key=body.key, value_encrypted=encrypted, version=1, created_by=user.id)
    db.add(secret)
    await db.commit()
    await db.refresh(secret)
    # Save version history
    db.add(SecretVersion(secret_id=secret.id, value_encrypted=encrypted, version=1, created_by=user.id))
    await db.commit()
    return SecretResponse.model_validate(secret)


@router.get("/secrets/{secret_id}/value", response_model=SecretValueResponse)
async def get_secret_value(secret_id: int, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    """Get decrypted secret value. This action is audit-logged."""
    result = await db.execute(
        select(Secret).join(Vault).where(Secret.id == secret_id, Vault.user_id == user.id)
    )
    secret = result.scalar_one_or_none()
    if not secret: raise HTTPException(status_code=404, detail="Secret not found")
    decrypted = decrypt_secret(secret.value_encrypted)
    logger.info("Secret %d accessed by user %d", secret_id, user.id)
    return SecretValueResponse(id=secret.id, key=secret.key, value=decrypted, version=secret.version)


@router.put("/secrets/{secret_id}", response_model=SecretResponse)
async def update_secret(secret_id: int, body: SecretCreate, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Secret).join(Vault).where(Secret.id == secret_id, Vault.user_id == user.id))
    secret = result.scalar_one_or_none()
    if not secret: raise HTTPException(status_code=404, detail="Secret not found")
    encrypted = encrypt_secret(body.value)
    secret.value_encrypted = encrypted
    secret.version += 1
    secret.key = body.key
    db.add(SecretVersion(secret_id=secret.id, value_encrypted=encrypted, version=secret.version, created_by=user.id))
    await db.commit()
    await db.refresh(secret)
    return SecretResponse.model_validate(secret)


@router.delete("/secrets/{secret_id}", status_code=204)
async def delete_secret(secret_id: int, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Secret).join(Vault).where(Secret.id == secret_id, Vault.user_id == user.id))
    secret = result.scalar_one_or_none()
    if not secret: raise HTTPException(status_code=404, detail="Secret not found")
    await db.delete(secret)
    await db.commit()
