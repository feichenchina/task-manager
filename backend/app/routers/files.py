import os
import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Attachment, Task, User
from app.schemas import AttachmentOut
from app.auth import get_current_user
from app.utils import log_activity

UPLOAD_DIR = "/app/data/uploads"
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

router = APIRouter(prefix="/api/tasks/{task_id}/files", tags=["文件管理"])


@router.post("", response_model=AttachmentOut)
async def upload_file(
    task_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 验证任务存在
    result = await db.execute(select(Task).where(Task.id == task_id))
    if not result.scalar_one_or_none():
        raise HTTPException(404, "任务不存在")

    # 验证文件大小
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, f"文件大小不能超过 {MAX_FILE_SIZE // 1024 // 1024}MB")

    # 保存文件
    task_dir = os.path.join(UPLOAD_DIR, str(task_id))
    os.makedirs(task_dir, exist_ok=True)

    ext = os.path.splitext(file.filename)[1] if file.filename else ""
    stored_name = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(task_dir, stored_name)

    with open(filepath, "wb") as f:
        f.write(content)

    attachment = Attachment(
        task_id=task_id,
        filename=file.filename or "unnamed",
        filepath=filepath,
        filesize=len(content),
        content_type=file.content_type or "application/octet-stream",
        uploader_id=current_user.id,
    )
    db.add(attachment)
    await db.flush()
    await log_activity(db, current_user.id, "upload_file", task_id, f"上传文件: {file.filename}")
    await db.commit()
    await db.refresh(attachment)

    result = await db.execute(
        select(Attachment)
        .options(selectinload(Attachment.uploader))
        .where(Attachment.id == attachment.id)
    )
    return result.scalar_one()


@router.get("", response_model=List[AttachmentOut])
async def list_files(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Attachment)
        .options(selectinload(Attachment.uploader))
        .where(Attachment.task_id == task_id)
        .order_by(Attachment.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{file_id}/download")
async def download_file(
    task_id: int,
    file_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Attachment).where(Attachment.id == file_id, Attachment.task_id == task_id)
    )
    attachment = result.scalar_one_or_none()
    if not attachment:
        raise HTTPException(404, "文件不存在")
    if not os.path.exists(attachment.filepath):
        raise HTTPException(404, "文件已丢失")
    return FileResponse(
        attachment.filepath,
        filename=attachment.filename,
        media_type=attachment.content_type,
    )


@router.delete("/{file_id}")
async def delete_file(
    task_id: int,
    file_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Attachment).where(Attachment.id == file_id, Attachment.task_id == task_id)
    )
    attachment = result.scalar_one_or_none()
    if not attachment:
        raise HTTPException(404, "文件不存在")

    # 删除物理文件
    if os.path.exists(attachment.filepath):
        os.remove(attachment.filepath)

    filename = attachment.filename
    await log_activity(db, current_user.id, "delete_file", task_id, f"删除文件: {filename}")
    await db.delete(attachment)
    await db.commit()
    return {"detail": "已删除"}
