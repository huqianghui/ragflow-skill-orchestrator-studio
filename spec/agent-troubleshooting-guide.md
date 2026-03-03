# Agent Troubleshooting Guide

本指南用于后续 coding agent 在本项目中快速排查问题、定位文件、执行验证。

## 1. 当前项目状态（2026-02-27）
- 后端：FastAPI + SQLAlchemy + Alembic + PostgreSQL
- 前端：Vue 3 + Vite + @logicflow/core
- 关键文档：
  - `spec/pipeline-dsl.md`
  - `spec/api-contract.md`
  - `spec/execution-state-machine.md`

## 2. 快速定位地图

### 2.1 后端核心文件
- 应用入口：`backend/app/main.py`
- Pipeline API：`backend/app/api/pipelines.py`
- Run API：`backend/app/api/runs.py`
- 数据库会话：`backend/app/db.py`
- 数据模型：`backend/app/models.py`
- DSL 校验：`backend/app/core/validation.py`
- Alembic 配置：`backend/alembic.ini`, `backend/alembic/env.py`
- 首个迁移：`backend/alembic/versions/20260227_0001_init_schema.py`

### 2.2 前端核心文件
- 入口：`frontend/src/main.ts`
- 路由：`frontend/src/router/index.ts`
- 主编排页：`frontend/src/views/PipelinePage.vue`
- 运行列表：`frontend/src/views/RunsPage.vue`
- API 客户端：`frontend/src/api/client.ts`
- 样式：`frontend/src/styles.css`
- 构建配置：`frontend/vite.config.ts`

## 3. 全检基线命令

### 3.1 静态问题扫描
- VS Code Problems：直接执行 errors 工具全仓扫描

### 3.2 后端验证
```bash
cd backend
/home/azureuser/ragflow-skill-orchestrator-studio/.venv/bin/python -m compileall app
```

### 3.3 前端验证
```bash
cd frontend
npm install
npm run build
```

## 4. 已知问题与结论

### 4.1 LogicFlow 依赖坑（已修复）
- 现象：`logicflow@^2.0.10` 无法安装（ETARGET）
- 根因：应使用 scoped 包 `@logicflow/core`
- 当前正确配置：
  - `frontend/package.json`: `"@logicflow/core": "^2.1.11"`
  - `frontend/src/views/PipelinePage.vue`: `import LogicFlow from '@logicflow/core'`
  - 样式导入：`@logicflow/core/es/index.css`

### 4.2 前端构建提示
- 现象：chunk 大小警告（>500kB）
- 影响：非阻塞，构建成功
- 后续优化：按需做路由懒加载或 `manualChunks`

## 5. 高频问题排查 SOP

### 5.1 API 404/500
1. 确认后端是否启动：`uvicorn app.main:app --reload --port 8000`
2. 确认前端代理：`frontend/vite.config.ts` 的 `/api -> http://localhost:8000`
3. 打开 `http://localhost:8000/docs` 验证路由存在

### 5.2 数据库相关报错
1. 检查 `DATABASE_URL`
2. 执行迁移：`cd backend && alembic upgrade head`
3. 确认 PostgreSQL 数据库已创建：`ragflow_orchestrator`

### 5.3 DSL 保存失败
1. 先看前端 `PipelinePage.vue` 的状态提示
2. 再看后端返回 `PIPELINE_VALIDATION_FAILED` 的 `details`
3. 重点检查：
   - 至少一个 `input` 与一个 `output`
   - DAG 无环
   - 边 `from/to` 指向有效节点
   - 节点/边 ID 不重复

### 5.4 DSL 导入失败
1. 先看导入面板错误列表（路径化信息）
2. 优先修复：
   - `nodes`/`edges` 是否为数组
   - `nodes[i].id/type` 是否存在
   - `edges[i].id/from/to` 是否存在
   - `mapping` 是否为对象

## 6. 推荐排障顺序（Agent 工作流）
1. 先全仓 `get_errors`
2. 再前端 `npm run build`
3. 再后端 `python -m compileall app`
4. 若涉及 DB：执行 Alembic 迁移
5. 最后跑手动链路：创建 pipeline -> 保存草稿 -> 发布 -> 触发 run

## 7. 修改前检查清单
- 是否与 3 份契约文档一致（DSL/API/状态机）
- 是否破坏响应包络结构（requestId/traceId/data/error）
- 是否引入新依赖且版本可安装
- 是否更新 README 或本文档中的启动/排障步骤

## 8. 建议后续增强（非阻塞）
- 前端路由懒加载，降低构建产物体积
- `PipelinePage.vue` 拆分组件（节点面板、边面板、导入导出面板）
- 后端补充集成测试：Pipeline/Version/Run 主链路
