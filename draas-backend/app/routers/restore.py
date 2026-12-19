"""
Restore endpoints — request and track restore jobs.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import log_action
from app.auth import get_current_user
from app.database import get_db
from app.models import AuditAction, Backup, Machine, RestoreJob, User
from app.schemas import RestoreOut, RestoreRequest

router = APIRouter(prefix="/api/restore", tags=["restore"])


@router.get("/", response_model=list[RestoreOut])
async def list_restore_jobs(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all restore jobs for the current user."""
    result = await db.execute(
        select(RestoreJob)
        .join(Backup)
        .join(Machine, Backup.machine_id == Machine.id)
        .where(Machine.owner_id == user.id)
        .order_by(RestoreJob.requested_at.desc())
    )
    return result.scalars().all()


@router.post("/", response_model=RestoreOut, status_code=status.HTTP_201_CREATED)
async def request_restore(
    body: RestoreRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a restore job — the agent on the target machine
    will pick it up and download the backup file.
    """
    # Verify the backup belongs to this user
    result = await db.execute(
        select(Backup).join(Machine).where(Backup.id == body.backup_id, Machine.owner_id == user.id)
    )
    backup = result.scalar_one_or_none()
    if not backup:
        raise HTTPException(status_code=404, detail="Backup not found")

    # Verify the target machine belongs to this user
    result = await db.execute(
        select(Machine).where(Machine.id == body.target_machine_id, Machine.owner_id == user.id)
    )
    target = result.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="Target machine not found")

    job = RestoreJob(
        backup_id=body.backup_id,
        target_machine_id=body.target_machine_id,
    )
    db.add(job)
    await log_action(
        db, user_id=user.id, action=AuditAction.restore_requested,
        resource_type="restore_job", resource_id=job.id,
        detail=f"Restore requested: backup {body.backup_id} to machine {body.target_machine_id}",
    )
    await db.commit()
    await db.refresh(job)
    return job


@router.get("/{job_id}", response_model=RestoreOut)
async def get_restore_job(
    job_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(RestoreJob)
        .join(Backup)
        .join(Machine, Backup.machine_id == Machine.id)
        .where(RestoreJob.id == job_id, Machine.owner_id == user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Restore job not found")
    return job
