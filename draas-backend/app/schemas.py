"""
Pydantic schemas — what the API sends and receives (separate from DB models).
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

# ---------- Auth ----------

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str | None
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ---------- Machines ----------

class MachineCreate(BaseModel):
    name: str
    hostname: str | None = None
    ip_address: str | None = None
    os_info: str | None = None


class MachineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    hostname: str | None
    ip_address: str | None
    os_info: str | None
    agent_version: str | None
    last_seen: datetime | None
    is_active: bool
    created_at: datetime


# ---------- API Keys ----------

class ApiKeyCreate(BaseModel):
    label: str


class ApiKeyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    label: str
    key_prefix: str
    is_active: bool
    last_used_at: datetime | None
    created_at: datetime
    machine_id: str


class ApiKeyCreated(ApiKeyOut):
    raw_key: str


# ---------- Backups ----------

class BackupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    file_name: str
    file_size: int
    status: str
    checksum: str | None
    error_message: str | None
    started_at: datetime
    completed_at: datetime | None
    machine_id: str


# ---------- Restore ----------

class RestoreRequest(BaseModel):
    backup_id: str
    target_machine_id: str


class RestoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: str
    error_message: str | None
    requested_at: datetime
    completed_at: datetime | None
    backup_id: str
    target_machine_id: str


# ---------- Alerts ----------

class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    alert_type: str
    severity: str
    message: str
    is_read: bool
    created_at: datetime
    machine_id: str | None


# ---------- Reports ----------

class DashboardReport(BaseModel):
    total_machines: int
    active_machines: int
    total_backups: int
    successful_backups: int
    failed_backups: int
    total_storage_bytes: int
    total_restore_jobs: int
    pending_restore_jobs: int
    unread_alerts: int


# ---------- Audit Logs ----------

class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    action: str
    resource_type: str
    resource_id: str | None
    detail: str | None
    ip_address: str | None
    created_at: datetime
    user_id: str
