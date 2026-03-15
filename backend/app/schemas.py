"""Pydantic schemas for request/response validation – Jira-style task manager."""
import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
from app.models import UserRole, TaskStatus, TaskPriority, TaskType, SprintStatus


# ─── Auth ────────────────────────────────────────────────────────
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


# ─── User ────────────────────────────────────────────────────────
class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    display_name: str = ""
    role: UserRole = UserRole.user


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    display_name: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str = ""
    email: str
    role: UserRole
    avatar_color: str = "#409eff"
    is_active: bool
    created_at: datetime.datetime

    model_config = {"from_attributes": True}


class UserBrief(BaseModel):
    """Lightweight user info for embedding in other responses."""
    id: int
    username: str
    display_name: str = ""
    avatar_color: str = "#409eff"

    model_config = {"from_attributes": True}


# ─── Project ─────────────────────────────────────────────────────
class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    key: str = Field(..., min_length=2, max_length=10, pattern=r"^[A-Z][A-Z0-9]{1,9}$")
    description: str = ""


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class ProjectOut(BaseModel):
    id: int
    name: str
    key: str
    description: str
    owner_id: int
    owner: Optional[UserBrief] = None
    task_counter: int = 0
    created_at: datetime.datetime

    model_config = {"from_attributes": True}


class ProjectBrief(BaseModel):
    id: int
    name: str
    key: str

    model_config = {"from_attributes": True}


# ─── Sprint ──────────────────────────────────────────────────────
class SprintCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    goal: str = ""
    project_id: int
    start_date: Optional[datetime.datetime] = None
    end_date: Optional[datetime.datetime] = None


class SprintUpdate(BaseModel):
    name: Optional[str] = None
    goal: Optional[str] = None
    start_date: Optional[datetime.datetime] = None
    end_date: Optional[datetime.datetime] = None


class SprintOut(BaseModel):
    id: int
    name: str
    goal: str
    project_id: int
    status: SprintStatus
    start_date: Optional[datetime.datetime] = None
    end_date: Optional[datetime.datetime] = None
    created_at: datetime.datetime
    task_count: int = 0

    model_config = {"from_attributes": True}


# ─── Label ───────────────────────────────────────────────────────
class LabelCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    color: str = Field(default="#409eff", max_length=7)
    project_id: Optional[int] = None


class LabelOut(BaseModel):
    id: int
    name: str
    color: str
    project_id: Optional[int] = None

    model_config = {"from_attributes": True}


# ─── Comment ─────────────────────────────────────────────────────
class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1)


class CommentUpdate(BaseModel):
    content: str = Field(..., min_length=1)


class CommentOut(BaseModel):
    id: int
    task_id: int
    user_id: int
    user: Optional[UserBrief] = None
    content: str
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = {"from_attributes": True}


# ─── Task ────────────────────────────────────────────────────────
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    task_type: TaskType = TaskType.task
    status: TaskStatus = TaskStatus.todo
    priority: TaskPriority = TaskPriority.medium
    parent_id: Optional[int] = None
    project_id: Optional[int] = None
    sprint_id: Optional[int] = None
    assignee_id: Optional[int] = None
    estimated_hours: Optional[float] = None
    story_points: Optional[int] = None
    due_date: Optional[datetime.datetime] = None
    label_ids: List[int] = []


class SubtaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    project_id: Optional[int] = None
    sprint_id: Optional[int] = None
    assignee_id: Optional[int] = None
    priority: TaskPriority = TaskPriority.medium
    due_date: Optional[datetime.datetime] = None
    label_ids: List[int] = []


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    task_type: Optional[TaskType] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    assignee_id: Optional[int] = None
    sprint_id: Optional[int] = None
    estimated_hours: Optional[float] = None
    actual_hours: Optional[float] = None
    story_points: Optional[int] = None
    due_date: Optional[datetime.datetime] = None
    sort_order: Optional[int] = None
    label_ids: Optional[List[int]] = None
    siyuan_url: Optional[str] = None


class TaskBrief(BaseModel):
    """Card-level representation (for board columns & lists)."""
    id: int
    task_key: Optional[str] = None
    title: str
    task_type: TaskType
    status: TaskStatus
    priority: TaskPriority
    sort_order: int = 0
    story_points: Optional[int] = None
    sprint_id: Optional[int] = None
    assignee: Optional[UserBrief] = None
    labels: List[LabelOut] = []
    due_date: Optional[datetime.datetime] = None
    created_at: datetime.datetime

    model_config = {"from_attributes": True}


class TaskOut(BaseModel):
    """Full task representation (for detail view)."""
    id: int
    task_key: Optional[str] = None
    title: str
    description: str
    task_type: TaskType
    status: TaskStatus
    priority: TaskPriority
    level: int
    sort_order: int = 0
    story_points: Optional[int] = None
    parent_id: Optional[int] = None
    project_id: Optional[int] = None
    project: Optional[ProjectBrief] = None
    sprint_id: Optional[int] = None
    creator_id: int
    creator: Optional[UserBrief] = None
    assignee_id: Optional[int] = None
    assignee: Optional[UserBrief] = None
    estimated_hours: Optional[float] = None
    actual_hours: Optional[float] = None
    due_date: Optional[datetime.datetime] = None
    share_token: Optional[str] = None
    share_enabled: bool = False
    share_expires_at: Optional[datetime.datetime] = None
    siyuan_url: Optional[str] = None
    siyuan_last_synced_at: Optional[datetime.datetime] = None
    labels: List[LabelOut] = []
    children: List["TaskBrief"] = []
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = {"from_attributes": True}


class TaskTree(TaskOut):
    children: List["TaskTree"] = []

    model_config = {"from_attributes": True}


class TaskMoveRequest(BaseModel):
    """Board drag-and-drop: change status and/or position."""
    status: TaskStatus
    sort_order: int = 0


class TaskBatchMoveRequest(BaseModel):
    """Batch reorder tasks in a column."""
    task_ids: List[int]
    status: TaskStatus


class TaskShareCreate(BaseModel):
    expires_in_hours: Optional[int] = Field(default=168, ge=1, le=24 * 90)


class TaskShareOut(BaseModel):
    token: str
    share_url: str
    expires_at: Optional[datetime.datetime] = None


class TaskSiYuanLinkRequest(BaseModel):
    siyuan_url: str = Field(min_length=1, max_length=500)


class TaskSiYuanSyncRequest(BaseModel):
    content: str = Field(min_length=1)


class TaskSiYuanSyncOut(BaseModel):
    task_id: int
    siyuan_url: str
    synced_at: datetime.datetime
    detail: str


# ─── Activity Log ────────────────────────────────────────────────
class ActivityLogOut(BaseModel):
    id: int
    user_id: int
    user: Optional[UserBrief] = None
    task_id: Optional[int] = None
    project_id: Optional[int] = None
    action: str
    detail: str
    created_at: datetime.datetime

    model_config = {"from_attributes": True}


# ─── Attachment ──────────────────────────────────────────────────
class AttachmentOut(BaseModel):
    id: int
    task_id: int
    filename: str
    filesize: int
    content_type: str
    uploader_id: int
    uploader: Optional[UserBrief] = None
    created_at: datetime.datetime

    model_config = {"from_attributes": True}


# ─── Dashboard Stats ─────────────────────────────────────────────
class DashboardStats(BaseModel):
    total_projects: int = 0
    total_tasks: int = 0
    my_tasks: int = 0
    todo_count: int = 0
    in_progress_count: int = 0
    in_review_count: int = 0
    done_count: int = 0
    cancelled_count: int = 0
    total_users: int = 0
    overdue_count: int = 0
    recent_activities: List[ActivityLogOut] = []
