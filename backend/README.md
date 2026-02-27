# Backend Quick Start

## 1) Install dependencies

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2) Prepare PostgreSQL

Create database and set connection string.

```bash
export DATABASE_URL='postgresql+psycopg://postgres:postgres@localhost:5432/ragflow_orchestrator'
```

## 3) Run migrations

```bash
alembic upgrade head
```

## 4) Run API

```bash
uvicorn app.main:app --reload --port 8000
```

## 5) OpenAPI

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 6) Implemented endpoints

- `GET /api/v1/healthz`
- `GET /api/v1/readyz`
- `POST /api/v1/pipelines`
- `GET /api/v1/pipelines`
- `GET /api/v1/pipelines/{pipelineId}`
- `PUT /api/v1/pipelines/{pipelineId}/draft`
- `DELETE /api/v1/pipelines/{pipelineId}`
- `POST /api/v1/pipelines/{pipelineId}/versions`
- `GET /api/v1/pipelines/{pipelineId}/versions`
- `GET /api/v1/pipelines/{pipelineId}/versions/{version}`
- `POST /api/v1/runs`
- `GET /api/v1/runs`
- `GET /api/v1/runs/{runId}`
- `GET /api/v1/runs/{runId}/nodes/{nodeId}/logs`
- `POST /api/v1/runs/{runId}/retry`

## 7) Notes

- 当前实现已切换 PostgreSQL 持久化。
- 执行引擎（Celery + Redis）尚未接入，本阶段完成 API + 数据持久化基线。