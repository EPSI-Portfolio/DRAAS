"""
Report endpoints — dashboard statistics and summaries.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.database import get_db
from app.models import (
    Alert,
    Backup,
    BackupStatus,
    Machine,
    RestoreJob,
    RestoreStatus,
    User,
)
from app.schemas import DashboardReport

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/dashboard", response_model=DashboardReport)
async def get_dashboard(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Aggregated stats for the current user's dashboard."""
    user_machines = select(Machine.id).where(Machine.owner_id == user.id)

    total_machines = await db.scalar(
        select(func.count()).select_from(Machine).where(Machine.owner_id == user.id)
    )
    active_machines = await db.scalar(
        select(func.count())
        .select_from(Machine)
        .where(Machine.owner_id == user.id, Machine.is_active.is_(True))
    )

    total_backups = await db.scalar(
        select(func.count()).select_from(Backup).where(Backup.machine_id.in_(user_machines))
    )
    successful_backups = await db.scalar(
        select(func.count())
        .select_from(Backup)
        .where(Backup.machine_id.in_(user_machines), Backup.status == BackupStatus.completed)
    )
    failed_backups = await db.scalar(
        select(func.count())
        .select_from(Backup)
        .where(Backup.machine_id.in_(user_machines), Backup.status == BackupStatus.failed)
    )

    total_storage = await db.scalar(
        select(func.coalesce(func.sum(Backup.file_size), 0))
        .where(Backup.machine_id.in_(user_machines), Backup.status == BackupStatus.completed)
    )

    total_restore_jobs = await db.scalar(
        select(func.count())
        .select_from(RestoreJob)
        .join(Backup)
        .where(Backup.machine_id.in_(user_machines))
    )
    pending_restore_jobs = await db.scalar(
        select(func.count())
        .select_from(RestoreJob)
        .join(Backup)
        .where(
            Backup.machine_id.in_(user_machines),
            RestoreJob.status == RestoreStatus.pending,
        )
    )

    unread_alerts = await db.scalar(
        select(func.count())
        .select_from(Alert)
        .where(Alert.user_id == user.id, Alert.is_read.is_(False))
    )

    return DashboardReport(
        total_machines=total_machines or 0,
        active_machines=active_machines or 0,
        total_backups=total_backups or 0,
        successful_backups=successful_backups or 0,
        failed_backups=failed_backups or 0,
        total_storage_bytes=total_storage or 0,
        total_restore_jobs=total_restore_jobs or 0,
        pending_restore_jobs=pending_restore_jobs or 0,
        unread_alerts=unread_alerts or 0,
    )
