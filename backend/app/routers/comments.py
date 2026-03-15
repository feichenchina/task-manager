"""Comments router – Jira-style task discussion threads."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Comment, Task, User
from app.schemas import CommentCreate, CommentUpdate, CommentOut
from app.auth import get_current_user
from app.utils import log_activity

router = APIRouter(prefix="/api/tasks/{task_id}/comments", tags=["评论"])


async def _get_task(task_id: int, db: AsyncSession):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "任务不存在")
    return task


@router.get("", response_model=List[CommentOut])
async def list_comments(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_task(task_id, db)
    result = await db.execute(
        select(Comment)
        .options(selectinload(Comment.user))
        .where(Comment.task_id == task_id)
        .order_by(Comment.created_at.asc())
    )
    return result.scalars().all()


@router.post("", response_model=CommentOut)
async def create_comment(
    task_id: int,
    body: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await _get_task(task_id, db)
    comment = Comment(
        task_id=task_id,
        user_id=current_user.id,
        content=body.content,
    )
    db.add(comment)
    await db.flush()
    await log_activity(db, current_user.id, "add_comment", task_id,
                       f"添加评论到任务: {task.title}", project_id=task.project_id)
    await db.commit()

    result = await db.execute(
        select(Comment).options(selectinload(Comment.user)).where(Comment.id == comment.id)
    )
    return result.scalar_one()


@router.put("/{comment_id}", response_model=CommentOut)
async def update_comment(
    task_id: int,
    comment_id: int,
    body: CommentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Comment).options(selectinload(Comment.user))
        .where(Comment.id == comment_id, Comment.task_id == task_id)
    )
    comment = result.scalar_one_or_none()
    if not comment:
        raise HTTPException(404, "评论不存在")
    if comment.user_id != current_user.id:
        raise HTTPException(403, "只能编辑自己的评论")
    comment.content = body.content
    await db.commit()
    await db.refresh(comment)
    return comment


@router.delete("/{comment_id}")
async def delete_comment(
    task_id: int,
    comment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Comment).where(Comment.id == comment_id, Comment.task_id == task_id)
    )
    comment = result.scalar_one_or_none()
    if not comment:
        raise HTTPException(404, "评论不存在")
    if comment.user_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(403, "无权限删除此评论")
    await db.delete(comment)
    await db.commit()
    return {"detail": "已删除"}
