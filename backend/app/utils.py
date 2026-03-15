from sqlalchemy.ext.asyncio import AsyncSession
from app.models import ActivityLog


async def log_activity(
    db: AsyncSession,
    user_id: int,
    action: str,
    task_id: int = None,
    detail: str = "",
    project_id: int = None,
):
    entry = ActivityLog(
        user_id=user_id,
        task_id=task_id,
        project_id=project_id,
        action=action,
        detail=detail,
    )
    db.add(entry)
    await db.flush()
