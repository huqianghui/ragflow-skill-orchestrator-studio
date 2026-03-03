# API Contract（MVP）

- 版本：v0.1
- 状态：Draft
- 协议：HTTP + JSON
- Base URL（本地）：`/api/v1`

## 1. 设计约束
- 执行必须基于已发布版本。
- 所有写操作可选支持 `Idempotency-Key`。
- 响应统一结构，错误统一错误码。

## 2. 统一响应结构

### 2.1 成功响应
```json
{
  "requestId": "req_xxx",
  "traceId": "trace_xxx",
  "data": {}
}
```

### 2.2 错误响应
```json
{
  "requestId": "req_xxx",
  "traceId": "trace_xxx",
  "error": {
    "code": "PIPELINE_VALIDATION_FAILED",
    "message": "validation failed",
    "details": []
  }
}
```

## 3. 错误码（MVP）
- `PIPELINE_NOT_FOUND`
- `VERSION_NOT_FOUND`
- `RUN_NOT_FOUND`
- `PIPELINE_VALIDATION_FAILED`
- `PIPELINE_NOT_PUBLISHED`
- `DAG_CYCLE_DETECTED`
- `NODE_CONFIG_INVALID`
- `RUN_ALREADY_EXISTS`
- `INTERNAL_ERROR`

## 4. Pipeline API

### 4.1 创建 Pipeline
- `POST /pipelines`

Request:
```json
{
  "name": "demo-pipeline",
  "description": "demo"
}
```

Response:
```json
{
  "requestId": "req_1",
  "traceId": "trace_1",
  "data": {
    "pipelineId": "pl_1",
    "name": "demo-pipeline",
    "status": "draft"
  }
}
```

### 4.2 获取 Pipeline 列表
- `GET /pipelines?page=1&pageSize=20&keyword=demo`

Response `data`:
```json
{
  "items": [],
  "page": 1,
  "pageSize": 20,
  "total": 0
}
```

### 4.3 获取 Pipeline 详情（草稿）
- `GET /pipelines/{pipelineId}`

### 4.4 更新草稿 DSL
- `PUT /pipelines/{pipelineId}/draft`

Request:
```json
{
  "dsl": {}
}
```

### 4.5 删除 Pipeline
- `DELETE /pipelines/{pipelineId}`

## 5. Version API

### 5.1 发布版本
- `POST /pipelines/{pipelineId}/versions`

Request:
```json
{
  "publishMessage": "first publish"
}
```

Response `data`:
```json
{
  "version": "v1",
  "status": "published",
  "publishedAt": "2026-02-27T00:00:00Z"
}
```

### 5.2 查询版本列表
- `GET /pipelines/{pipelineId}/versions`

### 5.3 获取指定版本 DSL
- `GET /pipelines/{pipelineId}/versions/{version}`

## 6. Run API

### 6.1 触发执行
- `POST /runs`

Headers:
- `Idempotency-Key`（推荐）

Request:
```json
{
  "pipelineId": "pl_1",
  "version": "v1",
  "input": {
    "query": "hello"
  },
  "executionId": "exec_20260227_001"
}
```

Response `data`:
```json
{
  "runId": "run_1",
  "status": "queued",
  "pipelineId": "pl_1",
  "version": "v1",
  "createdAt": "2026-02-27T00:00:00Z"
}
```

### 6.2 查询运行列表
- `GET /runs?pipelineId=pl_1&status=running&page=1&pageSize=20`

### 6.3 查询运行详情
- `GET /runs/{runId}`

Response `data`（示例摘要）：
```json
{
  "runId": "run_1",
  "status": "running",
  "startedAt": "2026-02-27T00:00:01Z",
  "finishedAt": null,
  "nodes": [
    {
      "nodeId": "n1",
      "status": "succeeded",
      "attempt": 1,
      "startedAt": "2026-02-27T00:00:01Z",
      "finishedAt": "2026-02-27T00:00:02Z",
      "error": null
    }
  ]
}
```

### 6.4 节点日志
- `GET /runs/{runId}/nodes/{nodeId}/logs?cursor=xxx&limit=200`

Response `data`:
```json
{
  "items": [
    {
      "timestamp": "2026-02-27T00:00:01Z",
      "level": "INFO",
      "message": "node started",
      "traceId": "trace_1"
    }
  ],
  "nextCursor": null
}
```

### 6.5 重试运行（MVP 简化）
- `POST /runs/{runId}/retry`

Request:
```json
{
  "mode": "failed_nodes"
}
```

## 7. 健康检查
- `GET /healthz`
- `GET /readyz`

## 8. 状态码约定
- 200：查询成功
- 201：创建成功
- 202：异步任务已受理
- 400：参数错误
- 404：资源不存在
- 409：幂等冲突或状态冲突
- 422：DSL/业务规则校验失败
- 500：服务内部错误

## 9. 幂等与并发约束
- `executionId` 在同一 `pipelineId + version` 下必须唯一。
- 同一 `Idempotency-Key` 的重复请求应返回同一 run 结果。
- 重试接口应避免重复创建并发 run（状态机层兜底）。

## 10. 鉴权（MVP）
- MVP 可先使用简化 JWT（本地开发模式）。
- 审计字段至少记录 `operator`、`operation`、`target`、`timestamp`。

## 11. OpenAPI 建议
后端以 FastAPI 自动生成 OpenAPI，并将本文件作为语义约束基线；如冲突，以 OpenAPI 与本文件共同修订。
