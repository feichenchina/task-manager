"""Projects router – Jira-style project management."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Project, User
from app.schemas import ProjectCreate, ProjectUpdate, ProjectOut
from app.auth import get_current_user
from app.utils import log_activity

router = APIRouter(prefix="/api/projects", tags=["项目管理"])


@router.post("", response_model=ProjectOut)
async def create_project(
    body: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Check key uniqueness
    exists = await db.execute(select(Project).where(Project.key == body.key))
    if exists.scalar_one_or_none():
        raise HTTPException(400, f"项目标识 '{body.key}' 已存在")

    project = Project(
        name=body.name,
        key=body.key,
        description=body.description,
        owner_id=current_user.id,
        task_counter=0,
    )
    db.add(project)
    await db.flush()
    await log_activity(db, current_user.id, "create_project",
                       project_id=project.id, detail=f"创建项目: {project.name}")
    await db.commit()
    await db.refresh(project)
    result = await db.execute(
        select(Project).options(selectinload(Project.owner)).where(Project.id == project.id)
    )
    return result.scalar_one()


@router.get("", response_model=List[ProjectOut])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Project).options(selectinload(Project.owner)).order_by(Project.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Project).options(selectinload(Project.owner)).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(404, "项目不存在")
    return project


@router.put("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: int,
    body: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Project).options(selectinload(Project.owner)).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(404, "项目不存在")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}")
async def delete_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(404, "项目不存在")
    await log_activity(db, current_user.id, "delete_project",
                       project_id=project.id, detail=f"删除项目: {project.name}")
    await db.delete(project)
    await db.commit()
    return {"detail": "已删除"}
