from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.routers import auth, users, tasks, projects, comments, labels, logs, files, sprints


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="TaskFlow – Jira-style 任务管理平台",
    description="支持看板视图、项目管理、评论协作、标签分类的任务管理系统",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(tasks.router)
app.include_router(sprints.router)
app.include_router(comments.router)
app.include_router(labels.router)
app.include_router(logs.router)
app.include_router(files.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
