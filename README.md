# 任务管理平台

基于 **FastAPI + Vue3 + Element Plus + SQLite** 的轻量级任务管理系统。

## 功能特性

- ✅ **多层嵌套任务**：最多支持 5 层子任务嵌套
- ✅ **多用户系统**：注册/登录，JWT 认证
- ✅ **角色权限**：管理员和普通用户
- ✅ **仪表盘**：任务统计概览
- ✅ **任务管理**：列表视图 + 树状视图
- ✅ **Sprint 管理**：创建/启动/完成 Sprint，未完成任务自动回到 Backlog
- ✅ **路线图**：查看项目 Sprint 时间线与燃尽数据
- ✅ **我的工作**：按状态聚合个人任务
- ✅ **用户管理**：管理员可管理所有用户
- ✅ **Docker Compose 一键部署**

## 快速启动

```bash
cd /home/sunyanan/task-manager
docker compose up -d --build
```

- 前端：http://localhost:8080
- 后端 API：http://localhost:8000/docs

## 首次使用

1. 访问 http://localhost:8080
2. 切换到「注册」标签页
3. 注册第一个用户（建议选 admin 角色）
4. 登录后即可使用

## 技术栈

| 组件 | 技术 |
|---|---|
| 后端 | FastAPI + SQLAlchemy + SQLite |
| 前端 | Vue3 + Element Plus + Pinia |
| 认证 | JWT (python-jose) |
| 部署 | Docker Compose (Nginx + Uvicorn) |

## API 文档

启动后访问 http://localhost:8000/docs 查看 Swagger UI。

## 目录结构

```
task-manager/
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py          # FastAPI 入口
│       ├── config.py         # 配置
│       ├── database.py       # 数据库
│       ├── models.py         # 数据模型
│       ├── schemas.py        # Pydantic 模型
│       ├── auth.py           # 认证
│       └── routers/
│           ├── auth.py       # 注册/登录
│           ├── users.py      # 用户管理
│           └── tasks.py      # 任务管理
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    └── src/
        ├── main.js
        ├── App.vue
        ├── api.js            # Axios 封装
        ├── router.js         # 路由
        ├── stores/auth.js    # 状态管理
        ├── views/
        │   ├── Login.vue     # 登录/注册
        │   ├── Layout.vue    # 主布局
        │   ├── Dashboard.vue # 仪表盘
        │   ├── Tasks.vue     # 任务管理
        │   └── Users.vue     # 用户管理
        └── components/
            └── TaskTreeNode.vue  # 任务树节点
```
