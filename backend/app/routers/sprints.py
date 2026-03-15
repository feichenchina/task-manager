"""Sprints router – Jira-style sprint management."""
import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Sprint, SprintStatus, Task, TaskStatus, User, Project
from app.schemas import SprintCreate, SprintUpdate, SprintOut, TaskBrief
from app.auth import get_current_user
from app.utils import log_activity

router = APIRouter(prefix="/api/sprints", tags=["Sprint 管理"])


async def _get_sprint_or_404(sprint_id: int, db: AsyncSession) -> Sprint:
    result = await db.execute(
        select(Sprint).where(Sprint.id == sprint_id)
    )
    sprint = result.scalar_one_or_none()
    if not sprint:
        raise HTTPException(404, "Sprint 不存在")
    return sprint


@router.post("", response_model=SprintOut)
async def create_sprint(
    body: SprintCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """新建 Sprint（规划状态）。"""
    # 验证项目存在
    proj = await db.execute(select(Project).where(Project.id == body.project_id))
    if not proj.scalar_one_or_none():
        raise HTTPException(404, "项目不存在")

    sprint = Sprint(
        name=body.name,
        goal=body.goal,
        project_id=body.project_id,
        start_date=body.start_date,
        end_date=body.end_date,
        status=SprintStatus.planning,
    )
    db.add(sprint)
    await db.flush()
    await log_activity(db, current_user.id, "create_sprint", sprint.id,
                       f"创建 Sprint: {sprint.name}", project_id=body.project_id)
    await db.commit()
    return await _enrich(sprint.id, db)


@router.get("", response_model=List[SprintOut])
async def list_sprints(
    project_id: Optional[int] = None,
    status: Optional[SprintStatus] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = select(Sprint).order_by(Sprint.created_at.desc())
    if project_id:
        q = q.where(Sprint.project_id == project_id)
    if status:
        q = q.where(Sprint.status == status)
    result = await db.execute(q)
    sprints = result.scalars().all()
    return [await _enrich_obj(s, db) for s in sprints]


@router.get("/{sprint_id}", response_model=SprintOut)
async def get_sprint(
    sprint_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sprint = await _get_sprint_or_404(sprint_id, db)
    return await _enrich_obj(sprint, db)


@router.put("/{sprint_id}", response_model=SprintOut)
async def update_sprint(
    sprint_id: int,
    body: SprintUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sprint = await _get_sprint_or_404(sprint_id, db)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(sprint, field, value)
    await db.commit()
    return await _enrich(sprint_id, db)


@router.post("/{sprint_id}/start", response_model=SprintOut)
async def start_sprint(
    sprint_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """开始 Sprint。同一项目只能有一个 active Sprint。"""
    sprint = await _get_sprint_or_404(sprint_id, db)
    if sprint.status != SprintStatus.planning:
        raise HTTPException(400, "只有规划中的 Sprint 才能启动")

    # 检查是否已有 active sprint
    existing = await db.execute(
        select(Sprint).where(
            Sprint.project_id == sprint.project_id,
            Sprint.status == SprintStatus.active,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(400, "该项目已有一个进行中的 Sprint，请先完成它")

    sprint.status = SprintStatus.active
    if not sprint.start_date:
        sprint.start_date = datetime.datetime.utcnow()
    await log_activity(db, current_user.id, "start_sprint", sprint.id,
                       f"启动 Sprint: {sprint.name}", project_id=sprint.project_id)
    await db.commit()
    return await _enrich(sprint_id, db)


@router.post("/{sprint_id}/complete", response_model=SprintOut)
async def complete_sprint(
    sprint_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """完成 Sprint，将未完成任务移回 Backlog（sprint_id=null）。"""
    sprint = await _get_sprint_or_404(sprint_id, db)
    if sprint.status != SprintStatus.active:
        raise HTTPException(400, "只有进行中的 Sprint 才能完成")

    # 未完成任务移回 Backlog
    undone = await db.execute(
        select(Task).where(
            Task.sprint_id == sprint_id,
            Task.status.notin_([TaskStatus.done, TaskStatus.cancelled]),
        )
    )
    moved = 0
    for task in undone.scalars().all():
        task.sprint_id = None
        moved += 1

    sprint.status = SprintStatus.completed
    sprint.end_date = datetime.datetime.utcnow()
    await log_activity(db, current_user.id, "complete_sprint", sprint.id,
                       f"完成 Sprint: {sprint.name}（{moved} 个未完成任务移回 Backlog）",
                       project_id=sprint.project_id)
    await db.commit()
    return await _enrich(sprint_id, db)


@router.delete("/{sprint_id}")
async def delete_sprint(
    sprint_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sprint = await _get_sprint_or_404(sprint_id, db)
    if sprint.status == SprintStatus.active:
        raise HTTPException(400, "进行中的 Sprint 不能直接删除，请先完成")

    # 移除关联任务的 sprint_id
    tasks = await db.execute(select(Task).where(Task.sprint_id == sprint_id))
    for t in tasks.scalars().all():
        t.sprint_id = None

    name = sprint.name
    project_id = sprint.project_id
    await db.delete(sprint)
    await log_activity(db, current_user.id, "delete_sprint", sprint_id,
                       f"删除 Sprint: {name}", project_id=project_id)
    await db.commit()
    return {"detail": "已删除"}


@router.get("/{sprint_id}/tasks", response_model=List[TaskBrief])
async def get_sprint_tasks(
    sprint_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取 Sprint 下所有顶层任务。"""
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Task)
        .options(selectinload(Task.assignee), selectinload(Task.labels))
        .where(Task.sprint_id == sprint_id, Task.parent_id.is_(None))
        .order_by(Task.sort_order.asc(), Task.created_at.desc())
    )
    return result.unique().scalars().all()


@router.get("/{sprint_id}/burndown")
async def get_burndown(
    sprint_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取 Sprint 燃尽图数据。"""
    sprint = await _get_sprint_or_404(sprint_id, db)

    result = await db.execute(
        select(Task).where(Task.sprint_id == sprint_id)
    )
    tasks = result.scalars().all()
    total = len(tasks)
    done = sum(1 for t in tasks if t.status in (TaskStatus.done, TaskStatus.cancelled))
    remaining = total - done

    total_points = sum(t.story_points or 0 for t in tasks)
    done_points = sum(t.story_points or 0 for t in tasks if t.status in (TaskStatus.done, TaskStatus.cancelled))

    return {
        "sprint_id": sprint_id,
        "sprint_name": sprint.name,
        "start_date": sprint.start_date,
        "end_date": sprint.end_date,
        "total_tasks": total,
        "done_tasks": done,
        "remaining_tasks": remaining,
        "total_points": total_points,
        "done_points": done_points,
        "remaining_points": total_points - done_points,
    }


async def _enrich(sprint_id: int, db: AsyncSession) -> SprintOut:
    result = await db.execute(select(Sprint).where(Sprint.id == sprint_id))
    sprint = result.scalar_one_or_none()
    if not sprint:
        raise HTTPException(404, "Sprint 不存在")
    return await _enrich_obj(sprint, db)


async def _enrich_obj(sprint: Sprint, db: AsyncSession) -> SprintOut:
    count_res = await db.execute(
        select(func.count(Task.id)).where(Task.sprint_id == sprint.id)
    )
    task_count = count_res.scalar() or 0
    out = SprintOut.model_validate(sprint)
    out.task_count = task_count
    return out
