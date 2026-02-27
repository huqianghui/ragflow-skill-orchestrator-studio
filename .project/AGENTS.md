# AGENTS Guide (GitHub Agent Convention)

> Scope: `/home/azureuser/ragflow-skill-orchestrator-studio`
>
> Purpose: 让后续 agent 在最短路径内完成定位、排障、修复与验证。

## 0) Health Snapshot (2026-02-27)
- ✅ Workspace static errors: pass (`get_errors` 无报错)
- ✅ Frontend build: pass (`cd frontend && npm run build`)
- ✅ Backend compile: pass (`cd backend && .venv/bin/python -m compileall app`)
- ⚠️ Alembic DB connectivity: fail (PostgreSQL 未启动，`127.0.0.1:5432 connection refused`)

## 1) Repository Map

### Backend
- Entry: `backend/app/main.py`
- APIs: `backend/app/api/pipelines.py`, `backend/app/api/runs.py`, `backend/app/api/health.py`
- DB: `backend/app/db.py`, `backend/app/models.py`
- Validation: `backend/app/core/validation.py`
- Migration: `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/20260227_0001_init_schema.py`

### Frontend
- Entry: `frontend/src/main.ts`
- Router: `frontend/src/router/index.ts`
- Pipeline editor: `frontend/src/views/PipelinePage.vue`
- Runs page: `frontend/src/views/RunsPage.vue`
- API client: `frontend/src/api/client.ts`
- Build config: `frontend/vite.config.ts`

### Specs / Contracts
- `docs/pipeline-dsl.md`
- `docs/api-contract.md`
- `docs/execution-state-machine.md`
- `docs/agent-troubleshooting-guide.md`
- `docs/pre-release-checklist.md`

## 2) Golden Commands (First 5 Minutes)

### 2.1 Frontend
```bash
cd frontend
npm install
npm run dev
npm run build
```

### 2.2 Backend
```bash
cd backend
source ../.venv/bin/activate
pip install -r requirements.txt
/home/azureuser/ragflow-skill-orchestrator-studio/.venv/bin/python -m compileall app
```

### 2.3 DB + Migration
```bash
export DATABASE_URL='postgresql+psycopg://postgres:postgres@localhost:5432/ragflow_orchestrator'
/home/azureuser/ragflow-skill-orchestrator-studio/.venv/bin/alembic upgrade head
```

## 3) Known Pitfalls (Important)

1. LogicFlow package naming
- Use `@logicflow/core` (NOT `logicflow@2.x`)
- CSS import must be: `@logicflow/core/es/index.css`

2. Alembic command path
- Use venv path explicitly:
  - `/home/azureuser/ragflow-skill-orchestrator-studio/.venv/bin/alembic ...`
- System `alembic` may not exist

3. DB startup dependency
- 当前默认依赖本地 PostgreSQL
- 若 DB 未启动，迁移与后端 DB 相关接口会失败

## 4) Incident Triage Flow

### A. Frontend fails
1. `npm install`
2. `npm run build`
3. 检查 `frontend/src/views/PipelinePage.vue` 的 LogicFlow import 与 CSS path

### B. Backend fails
1. `python -m compileall app`
2. 查看 `backend/app/main.py` 与 API 路由导入
3. 检查依赖版本是否与 `requirements.txt` 一致

### C. DB/migration fails
1. 确认 PostgreSQL 运行中
2. 校验 `DATABASE_URL`
3. 执行 `alembic upgrade head`
4. 若失败，先检查连接报错，再检查迁移脚本与表约束

## 5) DSL / Pipeline Debug Entry
- UI source: `frontend/src/views/PipelinePage.vue`
- Node property states: `nodeStateMap`
- Edge mapping states: `edgeStateMap`
- Import errors list: `importErrors`
- Export logic: `exportDslDownload()`

## 6) Required Validation Before Any Handoff
- [ ] `get_errors` 全仓通过
- [ ] `frontend npm run build` 通过
- [ ] `backend compileall` 通过
- [ ] 关键链路可跑：创建 pipeline -> 保存草稿 -> 发布 -> 触发 run
- [ ] 若涉及 DB 变更：`alembic upgrade head` 通过

## 7) Agent Working Rules
- 先遵循契约文档（DSL/API/状态机），再改代码
- 修复根因，不做临时补丁
- 修改后必须给出可复现验证命令
- 不要引入未验证的新依赖版本
- 非需求范围功能不扩张

## 8) Output Template for Next Agent
```markdown
### Agent Execution Report
- Scope:
- Files changed:
- Validation:
  - get_errors: pass/fail
  - frontend build: pass/fail
  - backend compile: pass/fail
  - db migration: pass/fail
- Risks:
- Next actions:
```
