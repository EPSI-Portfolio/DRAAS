"""
Alert endpoints — list, read, and dismiss alerts.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import log_action
from app.auth import get_current_user
from app.database import get_db
from app.models import Alert, AuditAction, User
from app.schemas import AlertOut

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/", response_model=list[AlertOut])
async def list_alerts(
    is_read: bool | None = None,
    severity: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List alerts for the current user, optionally filtered by read status or severity."""
    query = select(Alert).where(Alert.user_id == user.id).order_by(Alert.created_at.desc())
    if is_read is not None:
        query = query.where(Alert.is_read == is_read)
    if severity:
        query = query.where(Alert.severity == severity)
    result = await db.execute(query)
    return result.scalars().all()


@router.patch("/{alert_id}/read", response_model=AlertOut)
async def mark_alert_read(
    alert_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Alert).where(Alert.id == alert_id, Alert.user_id == user.id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.is_read = True
    await log_action(
        db, user_id=user.id, action=AuditAction.alert_read,
        resource_type="alert", resource_id=alert_id,
    )
    await db.commit()
    await db.refresh(alert)
    return alert


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_read(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        update(Alert).where(Alert.user_id == user.id, Alert.is_read.is_(False)).values(is_read=True)
    )
    await db.commit()


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert(
    alert_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Alert).where(Alert.id == alert_id, Alert.user_id == user.id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    await log_action(
        db, user_id=user.id, action=AuditAction.alert_deleted,
        resource_type="alert", resource_id=alert_id,
    )
    await db.delete(alert)
    await db.commit()
