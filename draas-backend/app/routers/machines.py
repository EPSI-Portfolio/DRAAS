"""
Machine endpoints — CRUD for client machines with the backup agent.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import log_action
from app.auth import generate_api_key, get_current_user, hash_api_key
from app.database import get_db
from app.models import ApiKey, AuditAction, Machine, User
from app.schemas import ApiKeyCreate, ApiKeyCreated, ApiKeyOut, MachineCreate, MachineOut

router = APIRouter(prefix="/api/machines", tags=["machines"])


@router.get("/", response_model=list[MachineOut])
async def list_machines(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Machine).where(Machine.owner_id == user.id).order_by(Machine.created_at.desc())
    )
    return result.scalars().all()


@router.post("/", response_model=MachineOut, status_code=status.HTTP_201_CREATED)
async def create_machine(
    body: MachineCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    machine = Machine(**body.model_dump(), owner_id=user.id)
    db.add(machine)
    await log_action(
        db, user_id=user.id, action=AuditAction.machine_created,
        resource_type="machine", resource_id=machine.id,
        detail=f"Machine '{body.name}' created",
    )
    await db.commit()
    await db.refresh(machine)
    return machine


@router.get("/{machine_id}", response_model=MachineOut)
async def get_machine(
    machine_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Machine).where(Machine.id == machine_id, Machine.owner_id == user.id)
    )
    machine = result.scalar_one_or_none()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
    return machine


@router.delete("/{machine_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_machine(
    machine_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Machine).where(Machine.id == machine_id, Machine.owner_id == user.id)
    )
    machine = result.scalar_one_or_none()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
    await log_action(
        db, user_id=user.id, action=AuditAction.machine_deleted,
        resource_type="machine", resource_id=machine_id,
        detail=f"Machine '{machine.name}' deleted",
    )
    await db.delete(machine)
    await db.commit()


# ---------- API Keys ----------

@router.post("/{machine_id}/api-keys", response_model=ApiKeyCreated, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    machine_id: str,
    body: ApiKeyCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Machine).where(Machine.id == machine_id, Machine.owner_id == user.id)
    )
    machine = result.scalar_one_or_none()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")

    raw_key = generate_api_key()
    api_key = ApiKey(
        label=body.label,
        key_hash=hash_api_key(raw_key),
        key_prefix=raw_key[:8],
        machine_id=machine_id,
    )
    db.add(api_key)
    await log_action(
        db, user_id=user.id, action=AuditAction.api_key_created,
        resource_type="api_key", resource_id=api_key.id,
        detail=f"API key '{body.label}' created for machine {machine_id}",
    )
    await db.commit()
    await db.refresh(api_key)

    return ApiKeyCreated(
        id=api_key.id,
        label=api_key.label,
        key_prefix=api_key.key_prefix,
        is_active=api_key.is_active,
        last_used_at=api_key.last_used_at,
        created_at=api_key.created_at,
        machine_id=api_key.machine_id,
        raw_key=raw_key,
    )


@router.get("/{machine_id}/api-keys", response_model=list[ApiKeyOut])
async def list_api_keys(
    machine_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Machine).where(Machine.id == machine_id, Machine.owner_id == user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Machine not found")

    result = await db.execute(
        select(ApiKey).where(ApiKey.machine_id == machine_id).order_by(ApiKey.created_at.desc())
    )
    return result.scalars().all()


@router.delete("/{machine_id}/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    machine_id: str,
    key_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Machine).where(Machine.id == machine_id, Machine.owner_id == user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Machine not found")

    result = await db.execute(
        select(ApiKey).where(ApiKey.id == key_id, ApiKey.machine_id == machine_id)
    )
    api_key = result.scalar_one_or_none()
    if not api_key:
        raise HTTPException(status_code=404, detail="API key not found")

    api_key.is_active = False
    await log_action(
        db, user_id=user.id, action=AuditAction.api_key_revoked,
        resource_type="api_key", resource_id=key_id,
        detail=f"API key '{api_key.label}' revoked for machine {machine_id}",
    )
    await db.commit()
