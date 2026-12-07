import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.identity import AuditEventType, UserRole


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1)


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


class UserCreateRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    full_name: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=12)
    role: UserRole = UserRole.VIEWER


class UserUpdateRequest(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None


class AuditLogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    timestamp: datetime
    user_id: uuid.UUID | None
    username: str | None
    role: str | None
    event_type: AuditEventType
    resource: str | None
    details: dict[str, Any] | None
    client_ip: str | None
    prev_hash: str
    entry_hash: str


class AuditLogPage(BaseModel):
    items: list[AuditLogItem]
    total: int
    limit: int
    offset: int


class AuditVerifyResponse(BaseModel):
    valid: bool
    checked_count: int
    first_invalid_id: int | None = None
    reason: str | None = None
