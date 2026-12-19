"""
SQLAlchemy models — the database tables.

Tables
------
users        — people who log in to the dashboard
machines     — client machines that have the backup agent installed
api_keys     — long-lived tokens that agents use to authenticate
backups      — one row per backup file stored in MinIO
restore_jobs — requests to restore a backup to a machine
alerts       — notifications about failures, warnings, and system events
audit_logs   — GDPR-compliant action log (who did what and when)
"""

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# ---------- Enums ----------

class BackupStatus(enum.StrEnum):
    pending = "pending"
    uploading = "uploading"
    completed = "completed"
    failed = "failed"


class RestoreStatus(enum.StrEnum):
    pending = "pending"
    downloading = "downloading"
    restoring = "restoring"
    completed = "completed"
    failed = "failed"


class AlertType(enum.StrEnum):
    backup_failed = "backup_failed"
    restore_failed = "restore_failed"
    machine_offline = "machine_offline"
    storage_warning = "storage_warning"


class AlertSeverity(enum.StrEnum):
    info = "info"
    warning = "warning"
    critical = "critical"


class AuditAction(enum.StrEnum):
    user_register = "user_register"
    user_login = "user_login"
    machine_created = "machine_created"
    machine_deleted = "machine_deleted"
    api_key_created = "api_key_created"
    api_key_revoked = "api_key_revoked"
    backup_uploaded = "backup_uploaded"
    backup_agent_uploaded = "backup_agent_uploaded"
    restore_requested = "restore_requested"
    alert_read = "alert_read"
    alert_deleted = "alert_deleted"


# ---------- Helpers ----------

def new_uuid() -> str:
    return str(uuid.uuid4())


# ---------- Models ----------

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))

    machines: Mapped[list["Machine"]] = relationship(back_populates="owner")


class Machine(Base):
    __tablename__ = "machines"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    hostname: Mapped[str] = mapped_column(String(255), nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)
    os_info: Mapped[str] = mapped_column(String(255), nullable=True)
    agent_version: Mapped[str] = mapped_column(String(50), nullable=True)
    last_seen: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))

    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    owner: Mapped["User"] = relationship(back_populates="machines")

    backups: Mapped[list["Backup"]] = relationship(back_populates="machine", cascade="all, delete-orphan")
    api_keys: Mapped[list["ApiKey"]] = relationship(back_populates="machine", cascade="all, delete-orphan")


class ApiKey(Base):
    __tablename__ = "api_keys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    key_prefix: Mapped[str] = mapped_column(String(8), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))

    machine_id: Mapped[str] = mapped_column(String(36), ForeignKey("machines.id"), nullable=False)
    machine: Mapped["Machine"] = relationship(back_populates="api_keys")


class Backup(Base):
    __tablename__ = "backups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, default=0)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    checksum: Mapped[str] = mapped_column(String(128), nullable=True)
    status: Mapped[BackupStatus] = mapped_column(
        SAEnum(BackupStatus, name="backup_status"), default=BackupStatus.pending
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    machine_id: Mapped[str] = mapped_column(String(36), ForeignKey("machines.id"), nullable=False)
    machine: Mapped["Machine"] = relationship(back_populates="backups")

    restore_jobs: Mapped[list["RestoreJob"]] = relationship(back_populates="backup")


class RestoreJob(Base):
    __tablename__ = "restore_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    status: Mapped[RestoreStatus] = mapped_column(
        SAEnum(RestoreStatus, name="restore_status"), default=RestoreStatus.pending
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    backup_id: Mapped[str] = mapped_column(String(36), ForeignKey("backups.id"), nullable=False)
    backup: Mapped["Backup"] = relationship(back_populates="restore_jobs")

    target_machine_id: Mapped[str] = mapped_column(String(36), ForeignKey("machines.id"), nullable=False)
    target_machine: Mapped["Machine"] = relationship()


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    alert_type: Mapped[AlertType] = mapped_column(
        SAEnum(AlertType, name="alert_type"), nullable=False
    )
    severity: Mapped[AlertSeverity] = mapped_column(
        SAEnum(AlertSeverity, name="alert_severity"), default=AlertSeverity.info
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))

    machine_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("machines.id"), nullable=True)
    machine: Mapped["Machine | None"] = relationship()

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    user: Mapped["User"] = relationship()


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    action: Mapped[AuditAction] = mapped_column(
        SAEnum(AuditAction, name="audit_action"), nullable=False
    )
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC), index=True)

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    user: Mapped["User"] = relationship()
