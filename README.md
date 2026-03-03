# RAGFlow Skill Orchestrator Studio

## Local Development

### 1) Start backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL='postgresql+psycopg://postgres:postgres@localhost:5432/ragflow_orchestrator'
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 2) Start frontend

```bash
cd frontend
npm install
npm run dev
npm run build
```

Frontend: `http://localhost:5173`

## MVP pages

- `/pipeline`: LogicFlow 编排页面（创建、保存草稿、发布、触发运行）
- `/runs`: 运行列表页面

## Agent Guide

- 排障与定位指南：`spec/agent-troubleshooting-guide.md`
- 上线前检查清单：`spec/pre-release-checklist.md`
