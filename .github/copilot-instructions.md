# AGENTS Guide (GitHub Agent Convention)

> Scope: `/home/azureuser/ragflow-skill-orchestrator-studio`
>
> Purpose: 让后续 agent 在最短路径内完成定位、排障、修复与验证。

## 0) Health Snapshot (2026-02-27)
- ✅ Workspace static errors: pass (`get_errors` 无报错)
- ✅ Frontend build: pass (`cd frontend && npm run build`)
- ✅ Backend compile: pass (`cd backend && .venv/bin/python -m compileall app`)
- ✅ Alembic DB connectivity: Docker PostgreSQL 容器 `ragflow-pg` 已就绪（`docker start ragflow-pg` 即可恢复）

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

### 2.3 DB：启动 Docker PostgreSQL（首次）
```bash
# 首次创建容器（镜像 postgres:16-alpine，已拉取）
docker run -d \
  --name ragflow-pg \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=ragflow_orchestrator \
  -p 5432:5432 \
  postgres:16-alpine

# 等待 PG 就绪
sleep 3
```

> 容器已存在时，直接 `docker start ragflow-pg` 即可（数据保留）。

### 2.4 DB Migration
```bash
export DATABASE_URL='postgresql+psycopg://postgres:postgres@localhost:5432/ragflow_orchestrator'
/home/azureuser/ragflow-skill-orchestrator-studio/.venv/bin/alembic upgrade head
```

### 2.5 容器管理
```bash
# 日常启停（数据保留）
docker start ragflow-pg
docker stop ragflow-pg

# 查看日志
docker logs ragflow-pg

# 彻底删除（清空数据，需重新迁移）
docker rm -f ragflow-pg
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
- 使用 Docker 容器 `ragflow-pg`（postgres:16-alpine）提供本地 PostgreSQL
- 容器名: `ragflow-pg`，端口: `5432`，用户/密码: `postgres/postgres`，库名: `ragflow_orchestrator`
- 每次重启机器后需执行 `docker start ragflow-pg` 再启动后端
- 若遇到 `connection refused`：先执行 `docker ps` 确认容器运行状态，再用 `docker start ragflow-pg` 恢复
- **不要替换为 SQLite**：迁移脚本中大量使用 `postgresql.JSONB`，不兼容 SQLite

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
1. 确认 Docker 容器运行中：`docker ps | grep ragflow-pg`
2. 若容器未运行：`docker start ragflow-pg && sleep 3`
3. 若容器不存在（首次或已删除）：参见 Section 2.3 重新创建
4. 校验 `DATABASE_URL` 环境变量是否已 export
5. 执行 `/home/azureuser/ragflow-skill-orchestrator-studio/.venv/bin/alembic upgrade head`
6. 若迁移失败：`docker logs ragflow-pg` 查看 PG 日志，再检查迁移脚本与表约束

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
