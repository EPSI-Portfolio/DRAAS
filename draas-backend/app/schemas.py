"""
Pydantic schemas — what the API sends and receives (separate from DB models).
"""

from datetime import datetime
from pydantic import BaseModel, EmailStr


# ---------- Auth ----------

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str | None = None


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str | None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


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
    id: str
    name: str
    hostname: str | None
    ip_address: str | None
    os_info: str | None
    agent_version: str | None
    last_seen: datetime | None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Backups ----------

class BackupOut(BaseModel):
    id: str
    file_name: str
    file_size: int
    status: str
    checksum: str | None
    error_message: str | None
    started_at: datetime
    completed_at: datetime | None
    machine_id: str

    class Config:
        from_attributes = True


# ---------- Restore ----------

class RestoreRequest(BaseModel):
    backup_id: str
    target_machine_id: str


class RestoreOut(BaseModel):
    id: str
    status: str
    error_message: str | None
    requested_at: datetime
    completed_at: datetime | None
    backup_id: str
    target_machine_id: str

    class Config:
        from_attributes = True
