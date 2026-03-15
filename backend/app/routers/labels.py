"""Labels router – tag management for tasks."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Label, User
from app.schemas import LabelCreate, LabelOut
from app.auth import get_current_user

router = APIRouter(prefix="/api/labels", tags=["标签"])


@router.post("", response_model=LabelOut)
async def create_label(
    body: LabelCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    label = Label(name=body.name, color=body.color, project_id=body.project_id)
    db.add(label)
    await db.commit()
    await db.refresh(label)
    return label


@router.get("", response_model=List[LabelOut])
async def list_labels(
    project_id: int = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = select(Label)
    if project_id is not None:
        q = q.where(Label.project_id == project_id)
    result = await db.execute(q.order_by(Label.id.asc()))
    return result.scalars().all()


@router.delete("/{label_id}")
async def delete_label(
    label_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Label).where(Label.id == label_id))
    label = result.scalar_one_or_none()
    if not label:
        raise HTTPException(404, "标签不存在")
    await db.delete(label)
    await db.commit()
    return {"detail": "已删除"}
