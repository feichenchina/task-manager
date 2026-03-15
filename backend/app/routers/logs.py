import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import ActivityLog, User
from app.schemas import ActivityLogOut
from app.auth import get_current_user

router = APIRouter(prefix="/api/logs", tags=["操作日志"])


@router.get("", response_model=List[ActivityLogOut])
async def list_logs(
    task_id: Optional[int] = None,
    user_id: Optional[int] = None,
    action: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = (
        select(ActivityLog)
        .options(selectinload(ActivityLog.user))
        .order_by(ActivityLog.created_at.desc())
    )
    if task_id:
        q = q.where(ActivityLog.task_id == task_id)
    if user_id:
        q = q.where(ActivityLog.user_id == user_id)
    if action:
        q = q.where(ActivityLog.action == action)
    q = q.offset(offset).limit(limit)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/count")
async def log_count(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total = (await db.execute(select(func.count(ActivityLog.id)))).scalar() or 0
    return {"count": total}
