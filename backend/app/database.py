import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import text
from app.config import DATABASE_URL


os.makedirs("data", exist_ok=True)

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with async_session() as session:
        yield session


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        if DATABASE_URL.startswith("sqlite"):
            users_check = await conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
            )
            has_users = users_check.scalar_one_or_none()
            if has_users:
                users_cols = await conn.execute(text("PRAGMA table_info(users)"))
                user_col_names = {row[1] for row in users_cols.fetchall()}

                if "display_name" not in user_col_names:
                    await conn.execute(text("ALTER TABLE users ADD COLUMN display_name VARCHAR(100) DEFAULT ''"))
                if "avatar_color" not in user_col_names:
                    await conn.execute(text("ALTER TABLE users ADD COLUMN avatar_color VARCHAR(7) DEFAULT '#409eff'"))

                await conn.execute(
                    text(
                        "UPDATE users SET display_name = username "
                        "WHERE display_name IS NULL OR display_name = ''"
                    )
                )
                await conn.execute(
                    text(
                        "UPDATE users SET avatar_color = '#409eff' "
                        "WHERE avatar_color IS NULL OR avatar_color = ''"
                    )
                )

            activity_logs_check = await conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' AND name='activity_logs'")
            )
            has_activity_logs = activity_logs_check.scalar_one_or_none()
            if has_activity_logs:
                logs_cols = await conn.execute(text("PRAGMA table_info(activity_logs)"))
                log_col_names = {row[1] for row in logs_cols.fetchall()}

                if "project_id" not in log_col_names:
                    await conn.execute(text("ALTER TABLE activity_logs ADD COLUMN project_id INTEGER"))

            table_check = await conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'")
            )
            has_tasks = table_check.scalar_one_or_none()
            if has_tasks:
                cols = await conn.execute(text("PRAGMA table_info(tasks)"))
                col_names = {row[1] for row in cols.fetchall()}

                if "task_key" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN task_key VARCHAR(20)"))
                if "task_type" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN task_type VARCHAR(7) DEFAULT 'task'"))
                if "sort_order" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN sort_order INTEGER DEFAULT 0"))
                if "project_id" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN project_id INTEGER"))
                if "sprint_id" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN sprint_id INTEGER"))
                if "story_points" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN story_points INTEGER"))
                if "estimated_hours" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN estimated_hours FLOAT"))
                if "actual_hours" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN actual_hours FLOAT"))
                if "share_token" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN share_token VARCHAR(64)"))
                if "share_enabled" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN share_enabled BOOLEAN DEFAULT 0"))
                if "share_expires_at" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN share_expires_at DATETIME"))
                if "siyuan_url" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN siyuan_url VARCHAR(500)"))
                if "siyuan_last_synced_at" not in col_names:
                    await conn.execute(text("ALTER TABLE tasks ADD COLUMN siyuan_last_synced_at DATETIME"))
