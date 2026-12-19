"""
Backup endpoints — list backups and receive uploads from the agent.
"""

import hashlib
import os
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import log_action
from app.auth import get_current_machine, get_current_user
from app.database import get_db
from app.models import AuditAction, Backup, BackupStatus, Machine, User
from app.schemas import BackupOut
from app.storage import upload_file

router = APIRouter(prefix="/api/backups", tags=["backups"])

TEMP_DIR = "/tmp/draas_uploads"


@router.get("/", response_model=list[BackupOut])
async def list_backups(
    machine_id: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all backups for the current user, optionally filtered by machine."""
    query = (
        select(Backup)
        .join(Machine)
        .where(Machine.owner_id == user.id)
        .order_by(Backup.started_at.desc())
    )
    if machine_id:
        query = query.where(Backup.machine_id == machine_id)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/upload", response_model=BackupOut, status_code=status.HTTP_201_CREATED)
async def upload_backup(
    machine_id: str = Form(...),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Receive a backup file from the agent, store it in MinIO,
    and save the metadata in PostgreSQL.
    """
    # Verify the machine belongs to this user
    result = await db.execute(
        select(Machine).where(Machine.id == machine_id, Machine.owner_id == user.id)
    )
    machine = result.scalar_one_or_none()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")

    # Save the uploaded file to a temp location
    os.makedirs(TEMP_DIR, exist_ok=True)
    safe_name = os.path.basename(file.filename)
    temp_path = os.path.join(TEMP_DIR, safe_name)

    sha256 = hashlib.sha256()
    file_size = 0
    with open(temp_path, "wb") as f:
        while chunk := await file.read(8192):
            f.write(chunk)
            sha256.update(chunk)
            file_size += len(chunk)

    checksum = sha256.hexdigest()
    storage_path = f"{machine_id}/{safe_name}"

    # Upload to MinIO
    try:
        await upload_file(temp_path, storage_path)
    except Exception as e:
        os.remove(temp_path)
        raise HTTPException(status_code=500, detail=f"Storage error: {e}")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    # Save metadata in PostgreSQL
    backup = Backup(
        file_name=safe_name,
        file_size=file_size,
        storage_path=storage_path,
        checksum=checksum,
        status=BackupStatus.completed,
        completed_at=datetime.now(UTC),
        machine_id=machine_id,
    )
    db.add(backup)
    await log_action(
        db, user_id=user.id, action=AuditAction.backup_uploaded,
        resource_type="backup", resource_id=backup.id,
        detail=f"Backup '{safe_name}' uploaded for machine {machine_id}",
    )
    await db.commit()
    await db.refresh(backup)
    return backup


@router.post("/agent/upload", response_model=BackupOut, status_code=status.HTTP_201_CREATED)
async def agent_upload_backup(
    file: UploadFile = File(...),
    machine: Machine = Depends(get_current_machine),
    db: AsyncSession = Depends(get_db),
):
    """Receive a backup file from an agent authenticated via API key."""
    os.makedirs(TEMP_DIR, exist_ok=True)
    safe_name = os.path.basename(file.filename)
    temp_path = os.path.join(TEMP_DIR, safe_name)

    sha256 = hashlib.sha256()
    file_size = 0
    with open(temp_path, "wb") as f:
        while chunk := await file.read(8192):
            f.write(chunk)
            sha256.update(chunk)
            file_size += len(chunk)

    checksum = sha256.hexdigest()
    storage_path = f"{machine.id}/{safe_name}"

    try:
        await upload_file(temp_path, storage_path)
    except Exception as e:
        os.remove(temp_path)
        raise HTTPException(status_code=500, detail=f"Storage error: {e}")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    backup = Backup(
        file_name=safe_name,
        file_size=file_size,
        storage_path=storage_path,
        checksum=checksum,
        status=BackupStatus.completed,
        completed_at=datetime.now(UTC),
        machine_id=machine.id,
    )
    db.add(backup)
    await log_action(
        db, user_id=machine.owner_id, action=AuditAction.backup_agent_uploaded,
        resource_type="backup", resource_id=backup.id,
        detail=f"Agent backup '{safe_name}' uploaded for machine {machine.id}",
    )
    await db.commit()
    await db.refresh(backup)
    return backup


@router.get("/{backup_id}", response_model=BackupOut)
async def get_backup(
    backup_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Backup).join(Machine).where(Backup.id == backup_id, Machine.owner_id == user.id)
    )
    backup = result.scalar_one_or_none()
    if not backup:
        raise HTTPException(status_code=404, detail="Backup not found")
    return backup
