"""
models/schemas.py — Pydantic-схемы валидации для всех сущностей.
"""
from datetime import datetime
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, Field, field_validator


# ── Enums ──
class RiskStatus(str, Enum):
    OPEN = "Open"
    MITIGATION = "Mitigation"
    CLOSED = "Closed"

class UserRole(str, Enum):
    MANAGER = "Менеджер"
    EMPLOYEE = "Сотрудник"

class ProjectStatus(str, Enum):
    ACTIVE = "Активный"
    COMPLETED = "Завершён"
    PAUSED = "Приостановлен"

class TaskStatus(str, Enum):
    NEW = "Новая"
    IN_PROGRESS = "В работе"
    DONE = "Завершена"

# ── Users ──
class UserCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: str = Field(..., min_length=3, max_length=255)
    role: UserRole = Field(UserRole.EMPLOYEE)

class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[str] = Field(None, min_length=3, max_length=255)
    role: Optional[UserRole] = None

class UserResponse(BaseModel):
    id: int; name: str; email: str; role: str; created_at: datetime
    class Config: from_attributes = True

# ── Categories ──
class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field("", max_length=1000)

class CategoryResponse(BaseModel):
    id: int; name: str; description: str
    class Config: from_attributes = True

# ── Projects ──
class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str = Field("", max_length=2000)
    status: ProjectStatus = Field(ProjectStatus.ACTIVE)

class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    status: Optional[ProjectStatus] = None

class ProjectResponse(BaseModel):
    id: int; name: str; description: str; status: str
    created_by: int; created_at: datetime
    creator_name: Optional[str] = None
    member_count: Optional[int] = 0
    task_count: Optional[int] = 0
    risk_count: Optional[int] = 0
    class Config: from_attributes = True

# ── Tasks ──
class TaskCreate(BaseModel):
    project_id: int
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field("", max_length=2000)
    status: TaskStatus = Field(TaskStatus.NEW)
    assigned_to: Optional[int] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    assigned_to: Optional[int] = None

class TaskResponse(BaseModel):
    id: int; project_id: int; title: str; description: str
    status: str; assigned_to: Optional[int]; created_at: datetime
    assignee_name: Optional[str] = None
    class Config: from_attributes = True

# ── Risks ──
class RiskCreate(BaseModel):
    project_id: int
    task_id: Optional[int] = None
    category_id: Optional[int] = None
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field("", max_length=2000)
    probability: int = Field(..., ge=1, le=5)
    impact: int = Field(..., ge=1, le=5)
    owner_id: int
    response_strategy: str = Field("", max_length=2000)
    status: RiskStatus = Field(RiskStatus.OPEN)
    @field_validator("title")
    def not_blank(cls, v):
        if not v.strip(): raise ValueError("Название не может быть пустым")
        return v.strip()

class RiskUpdate(BaseModel):
    task_id: Optional[int] = None
    category_id: Optional[int] = None
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    probability: Optional[int] = Field(None, ge=1, le=5)
    impact: Optional[int] = Field(None, ge=1, le=5)
    owner_id: Optional[int] = None
    response_strategy: Optional[str] = None
    status: Optional[RiskStatus] = None

class RiskResponse(BaseModel):
    id: int; project_id: int; task_id: Optional[int]; category_id: Optional[int]
    title: str; description: str; probability: int; impact: int; risk_score: int
    owner_id: int; response_strategy: str; status: str
    created_by: int; created_at: datetime
    owner_name: Optional[str] = None
    category_name: Optional[str] = None
    task_title: Optional[str] = None
    project_name: Optional[str] = None
    class Config: from_attributes = True

class RiskHistoryResponse(BaseModel):
    id: int; risk_id: int; field_name: str
    old_value: Optional[str]; new_value: Optional[str]
    changed_by: Optional[int]; changed_at: datetime
    changer_name: Optional[str] = None
    class Config: from_attributes = True

# ── Project Members ──
class ProjectMemberAdd(BaseModel):
    user_id: int

class ProjectMemberResponse(BaseModel):
    id: int; project_id: int; user_id: int
    user_name: Optional[str] = None; user_role: Optional[str] = None
    class Config: from_attributes = True
