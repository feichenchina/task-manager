"""Tasks router – Jira-style task CRUD with board/kanban support."""
import datetime
import secrets
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Task, TaskStatus, TaskType, User, Project, Label, task_labels, ActivityLog
from app.schemas import (
    TaskCreate, TaskUpdate, TaskOut, TaskBrief, TaskTree,
    TaskMoveRequest, TaskBatchMoveRequest, DashboardStats, ActivityLogOut,
    SubtaskCreate, TaskShareCreate, TaskShareOut,
    TaskSiYuanLinkRequest, TaskSiYuanSyncRequest, TaskSiYuanSyncOut,
)
from app.auth import get_current_user
from app.config import MAX_NESTING_LEVEL
from app.utils import log_activity

router = APIRouter(prefix="/api/tasks", tags=["任务管理"])


def _task_query():
    return select(Task).options(
        selectinload(Task.creator),
        selectinload(Task.assignee),
        selectinload(Task.labels),
        selectinload(Task.project),
        selectinload(Task.children).selectinload(Task.assignee),
        selectinload(Task.children).selectinload(Task.labels),
    )


async def _get_task_or_404(task_id: int, db: AsyncSession) -> Task:
    result = await db.execute(_task_query().where(Task.id == task_id))
    task = result.unique().scalar_one_or_none()
    if not task:
        raise HTTPException(404, "任务不存在")
    return task


async def _compute_level(parent_id: Optional[int], db: AsyncSession) -> int:
    if parent_id is None:
        return 1
    result = await db.execute(select(Task).where(Task.id == parent_id))
    parent = result.scalar_one_or_none()
    if not parent:
        raise HTTPException(404, "父任务不存在")
    if parent.level >= MAX_NESTING_LEVEL:
        raise HTTPException(400, f"嵌套层级不能超过 {MAX_NESTING_LEVEL} 层")
    return parent.level + 1


async def _assign_task_key(db: AsyncSession, project_id: int) -> str:
    """Generate next task key like PROJ-42."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(404, "项目不存在")
    project.task_counter = (project.task_counter or 0) + 1
    return f"{project.key}-{project.task_counter}"


@router.post("", response_model=TaskOut)
async def create_task(
    body: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    level = await _compute_level(body.parent_id, db)

    task = Task(
        title=body.title,
        description=body.description,
        task_type=body.task_type,
        status=body.status,
        priority=body.priority,
        level=level,
        parent_id=body.parent_id,
        project_id=body.project_id,
        sprint_id=body.sprint_id,
        creator_id=current_user.id,
        assignee_id=body.assignee_id,
        estimated_hours=body.estimated_hours,
        story_points=body.story_points,
        due_date=body.due_date,
    )

    # Generate task key if project is specified
    if body.project_id:
        task.task_key = await _assign_task_key(db, body.project_id)

    db.add(task)
    await db.flush()

    # Attach labels
    if body.label_ids:
        result = await db.execute(select(Label).where(Label.id.in_(body.label_ids)))
        labels = list(result.scalars().all())
        if labels:
            await db.execute(
                task_labels.insert(),
                [{"task_id": task.id, "label_id": label.id} for label in labels],
            )

    await log_activity(db, current_user.id, "create_task", task.id,
                       f"创建任务: {task.title}", project_id=body.project_id)
    await db.commit()
    return await _get_task_or_404(task.id, db)


@router.post("/{task_id}/subtasks", response_model=TaskOut)
async def create_subtask(
    task_id: int,
    body: SubtaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    parent = await _get_task_or_404(task_id, db)
    level = await _compute_level(task_id, db)

    project_id = body.project_id if body.project_id is not None else parent.project_id
    sprint_id = body.sprint_id if body.sprint_id is not None else parent.sprint_id

    task = Task(
        title=body.title,
        description=body.description,
        task_type=TaskType.subtask,
        status=TaskStatus.todo,
        priority=body.priority,
        level=level,
        parent_id=task_id,
        project_id=project_id,
        sprint_id=sprint_id,
        creator_id=current_user.id,
        assignee_id=body.assignee_id,
        due_date=body.due_date,
    )
    if project_id:
        task.task_key = await _assign_task_key(db, project_id)

    db.add(task)
    await db.flush()

    if body.label_ids:
        result = await db.execute(select(Label).where(Label.id.in_(body.label_ids)))
        labels = list(result.scalars().all())
        if labels:
            await db.execute(
                task_labels.insert(),
                [{"task_id": task.id, "label_id": label.id} for label in labels],
            )

    await log_activity(
        db,
        current_user.id,
        "create_subtask",
        task.id,
        f"创建子任务: {task.title}",
        project_id=project_id,
    )
    await db.commit()
    return await _get_task_or_404(task.id, db)


@router.get("/{task_id}/subtasks", response_model=List[TaskBrief])
async def list_subtasks(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_task_or_404(task_id, db)
    result = await db.execute(
        select(Task)
        .options(selectinload(Task.assignee), selectinload(Task.labels))
        .where(Task.parent_id == task_id)
        .order_by(Task.sort_order.asc(), Task.created_at.desc())
    )
    return result.unique().scalars().all()


@router.post("/{task_id}/share", response_model=TaskShareOut)
async def create_task_share_link(
    task_id: int,
    body: TaskShareCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await _get_task_or_404(task_id, db)
    token = secrets.token_urlsafe(24)
    task.share_token = token
    task.share_enabled = True
    task.share_expires_at = datetime.datetime.utcnow() + datetime.timedelta(hours=body.expires_in_hours or 168)

    await log_activity(db, current_user.id, "share_task", task.id, f"创建分享链接: {task.title}", project_id=task.project_id)
    await db.commit()

    share_url = f"{request.base_url}api/tasks/share/{token}"
    return TaskShareOut(token=token, share_url=share_url, expires_at=task.share_expires_at)


@router.delete("/{task_id}/share")
async def disable_task_share_link(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await _get_task_or_404(task_id, db)
    task.share_enabled = False
    task.share_token = None
    task.share_expires_at = None
    await log_activity(db, current_user.id, "unshare_task", task.id, f"关闭分享链接: {task.title}", project_id=task.project_id)
    await db.commit()
    return {"detail": "已关闭任务分享链接"}


@router.get("/share/{token}", response_model=TaskOut)
async def get_shared_task(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(_task_query().where(Task.share_token == token, Task.share_enabled.is_(True)))
    task = result.unique().scalar_one_or_none()
    if not task:
        raise HTTPException(404, "分享链接无效")
    if task.share_expires_at and task.share_expires_at < datetime.datetime.utcnow():
        raise HTTPException(410, "分享链接已过期")
    return task


@router.put("/{task_id}/siyuan/link", response_model=TaskOut)
async def link_task_to_siyuan(
    task_id: int,
    body: TaskSiYuanLinkRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await _get_task_or_404(task_id, db)
    task.siyuan_url = body.siyuan_url.strip()
    await log_activity(
        db,
        current_user.id,
        "link_siyuan",
        task.id,
        f"关联思源笔记: {task.siyuan_url}",
        project_id=task.project_id,
    )
    await db.commit()
    return await _get_task_or_404(task.id, db)


@router.post("/{task_id}/siyuan/sync", response_model=TaskSiYuanSyncOut)
async def sync_task_log_to_siyuan(
    task_id: int,
    body: TaskSiYuanSyncRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await _get_task_or_404(task_id, db)
    if not task.siyuan_url:
        raise HTTPException(400, "请先关联思源笔记地址")

    now = datetime.datetime.utcnow()
    task.siyuan_last_synced_at = now
    await log_activity(
        db,
        current_user.id,
        "siyuan_sync",
        task.id,
        f"同步到思源记录: {body.content[:120]}",
        project_id=task.project_id,
    )
    await db.commit()

    return TaskSiYuanSyncOut(
        task_id=task.id,
        siyuan_url=task.siyuan_url,
        synced_at=now,
        detail="已记录同步事件（可由本地思源脚本轮询 /api/logs 拉取并写入）",
    )


@router.get("", response_model=List[TaskBrief])
async def list_tasks(
    status: Optional[TaskStatus] = None,
    project_id: Optional[int] = None,
    sprint_id: Optional[int] = Query(None, description="0 = backlog (no sprint)"),
    parent_id: Optional[int] = Query(None, description="0 = top-level only"),
    assignee_id: Optional[int] = None,
    keyword: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = select(Task).options(
        selectinload(Task.assignee),
        selectinload(Task.labels),
    )
    if status:
        q = q.where(Task.status == status)
    if project_id is not None:
        q = q.where(Task.project_id == project_id)
    if sprint_id is not None:
        q = q.where(Task.sprint_id == (None if sprint_id == 0 else sprint_id))
    if parent_id is not None:
        q = q.where(Task.parent_id == (None if parent_id == 0 else parent_id))
    if assignee_id:
        q = q.where(Task.assignee_id == assignee_id)
    if keyword:
        q = q.where(or_(Task.title.ilike(f"%{keyword}%"), Task.task_key.ilike(f"%{keyword}%")))
    q = q.order_by(Task.sort_order.asc(), Task.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(q)
    return result.unique().scalars().all()


@router.get("/board", response_model=dict)
async def get_board(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Kanban board – returns tasks grouped by status columns."""
    q = (
        select(Task)
        .options(selectinload(Task.assignee), selectinload(Task.labels))
        .where(Task.project_id == project_id, Task.parent_id.is_(None))
        .order_by(Task.sort_order.asc(), Task.created_at.desc())
    )
    result = await db.execute(q)
    tasks = result.unique().scalars().all()

    columns = {}
    for s in TaskStatus:
        columns[s.value] = []
    for t in tasks:
        columns[t.status.value].append(TaskBrief.model_validate(t).model_dump())

    return {"columns": columns}


@router.get("/tree", response_model=List[TaskTree])
async def get_task_tree(
    project_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = _task_query().order_by(Task.sort_order.asc(), Task.created_at.desc())
    if project_id is not None:
        q = q.where(Task.project_id == project_id)
    result = await db.execute(q)
    all_tasks = result.unique().scalars().all()

    task_map = {t.id: t for t in all_tasks}
    children_map: dict[int, list] = {}
    roots = []

    for t in all_tasks:
        if t.parent_id and t.parent_id in task_map:
            children_map.setdefault(t.parent_id, []).append(t)
        else:
            roots.append(t)

    def build_tree(task: Task) -> dict:
        kids = children_map.get(task.id, [])
        data = TaskOut.model_validate(task).model_dump()
        data["children"] = [build_tree(k) for k in kids]
        return data

    return [build_tree(r) for r in roots]


@router.get("/stats", response_model=DashboardStats)
async def dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    now = datetime.datetime.utcnow()

    total_projects = (await db.execute(select(func.count(Project.id)))).scalar() or 0
    total = (await db.execute(select(func.count(Task.id)))).scalar() or 0
    my_tasks = (await db.execute(
        select(func.count(Task.id)).where(Task.assignee_id == current_user.id)
    )).scalar() or 0
    todo = (await db.execute(select(func.count(Task.id)).where(Task.status == TaskStatus.todo))).scalar() or 0
    in_prog = (await db.execute(select(func.count(Task.id)).where(Task.status == TaskStatus.in_progress))).scalar() or 0
    in_rev = (await db.execute(select(func.count(Task.id)).where(Task.status == TaskStatus.in_review))).scalar() or 0
    done = (await db.execute(select(func.count(Task.id)).where(Task.status == TaskStatus.done))).scalar() or 0
    cancelled = (await db.execute(select(func.count(Task.id)).where(Task.status == TaskStatus.cancelled))).scalar() or 0
    users = (await db.execute(select(func.count(User.id)))).scalar() or 0
    overdue = (await db.execute(
        select(func.count(Task.id)).where(
            Task.due_date < now,
            Task.status.notin_([TaskStatus.done, TaskStatus.cancelled]),
        )
    )).scalar() or 0

    # Recent activities
    log_result = await db.execute(
        select(ActivityLog).options(selectinload(ActivityLog.user))
        .order_by(ActivityLog.created_at.desc()).limit(10)
    )
    activities = [ActivityLogOut.model_validate(a) for a in log_result.scalars().all()]

    return DashboardStats(
        total_projects=total_projects,
        total_tasks=total,
        my_tasks=my_tasks,
        todo_count=todo,
        in_progress_count=in_prog,
        in_review_count=in_rev,
        done_count=done,
        cancelled_count=cancelled,
        total_users=users,
        overdue_count=overdue,
        recent_activities=activities,
    )


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await _get_task_or_404(task_id, db)


@router.put("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: int,
    body: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await _get_task_or_404(task_id, db)
    update_data = body.model_dump(exclude_unset=True)
    label_ids = update_data.pop("label_ids", None)

    for field, value in update_data.items():
        setattr(task, field, value)
    task.updated_at = datetime.datetime.utcnow()

    if label_ids is not None:
        await db.execute(task_labels.delete().where(task_labels.c.task_id == task.id))
        if label_ids:
            result = await db.execute(select(Label).where(Label.id.in_(label_ids)))
            labels = list(result.scalars().all())
            if labels:
                await db.execute(
                    task_labels.insert(),
                    [{"task_id": task.id, "label_id": label.id} for label in labels],
                )

    changes = ", ".join(f"{k}={v}" for k, v in update_data.items())
    await log_activity(db, current_user.id, "update_task", task.id,
                       f"更新任务: {changes}", project_id=task.project_id)
    await db.commit()
    return await _get_task_or_404(task.id, db)


@router.put("/{task_id}/move", response_model=TaskBrief)
async def move_task(
    task_id: int,
    body: TaskMoveRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Kanban drag-and-drop: change status and sort order."""
    result = await db.execute(
        select(Task).options(selectinload(Task.assignee), selectinload(Task.labels))
        .where(Task.id == task_id)
    )
    task = result.unique().scalar_one_or_none()
    if not task:
        raise HTTPException(404, "任务不存在")

    old_status = task.status.value
    task.status = body.status
    task.sort_order = body.sort_order
    task.updated_at = datetime.datetime.utcnow()

    await log_activity(db, current_user.id, "move_task", task.id,
                       f"移动任务: {old_status} → {body.status.value}",
                       project_id=task.project_id)
    await db.commit()
    await db.refresh(task)
    # Reload relations
    result2 = await db.execute(
        select(Task).options(selectinload(Task.assignee), selectinload(Task.labels))
        .where(Task.id == task_id)
    )
    return result2.unique().scalar_one()


@router.put("/batch/reorder")
async def batch_reorder(
    body: TaskBatchMoveRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Batch update sort order for tasks in a column."""
    for idx, tid in enumerate(body.task_ids):
        result = await db.execute(select(Task).where(Task.id == tid))
        task = result.scalar_one_or_none()
        if task:
            task.status = body.status
            task.sort_order = idx
    await db.commit()
    return {"detail": "ok"}


@router.delete("/{task_id}")
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await _get_task_or_404(task_id, db)
    title = task.title
    project_id = task.project_id
    await log_activity(db, current_user.id, "delete_task", task_id,
                       f"删除任务: {title}", project_id=project_id)
    await db.delete(task)
    await db.commit()
    return {"detail": "已删除（含子任务）"}
