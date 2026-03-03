# Pipeline DSL 规范（MVP）

- 版本：v0.1
- 状态：Draft
- 适用范围：RAGFlow Skill Orchestrator Studio（MVP）

## 1. 目标
定义 Pipeline 的可序列化描述格式（DSL），用于：
- 前端画布保存/加载
- 后端 DAG 校验
- 发布版本冻结
- 执行引擎按版本运行

MVP 目标是稳定可实现，不追求复杂语义。

## 2. 设计原则
- 同一份 DSL 可用于“编辑态”和“发布态”。
- 运行只能基于发布版本（不可变）。
- 图必须是 DAG（有向无环图）。
- 节点输入输出必须满足 schema 兼容。
- 允许扩展字段，但核心字段必须可校验。

## 3. 顶层结构
```json
{
  "pipelineId": "pl_01",
  "name": "demo-indexing-pipeline",
  "description": "MVP pipeline",
  "version": "v1",
  "status": "draft",
  "metadata": {
    "owner": "dev",
    "tags": ["demo"]
  },
  "settings": {
    "retryPolicy": {
      "maxAttempts": 2,
      "backoffMs": 1000
    },
    "timeoutMs": 300000,
    "failurePolicy": "fail_fast"
  },
  "nodes": [],
  "edges": [],
  "createdAt": "2026-02-27T00:00:00Z",
  "updatedAt": "2026-02-27T00:00:00Z"
}
```

## 4. 字段定义

### 4.1 顶层字段
- `pipelineId`：字符串，全局唯一。
- `name`：字符串，展示名称。
- `description`：字符串，可空。
- `version`：字符串，草稿阶段可为空；发布后必填且不可变。
- `status`：`draft` | `published`。
- `metadata`：扩展元数据。
- `settings`：运行默认策略。
- `nodes`：节点数组。
- `edges`：连线数组。
- `createdAt` / `updatedAt`：ISO 8601 时间戳。

### 4.2 settings
- `retryPolicy.maxAttempts`：整数，>=0。
- `retryPolicy.backoffMs`：整数，>=0。
- `timeoutMs`：整数，pipeline 全局超时。
- `failurePolicy`：`fail_fast`（MVP 固定）。

## 5. 节点模型

### 5.1 通用节点结构
```json
{
  "id": "node_1",
  "name": "FetchContent",
  "type": "http_skill",
  "config": {},
  "inputSchema": {},
  "outputSchema": {},
  "runtime": {
    "timeoutMs": 30000,
    "retry": {
      "maxAttempts": 1,
      "backoffMs": 500
    }
  },
  "ui": {
    "x": 100,
    "y": 120
  }
}
```

### 5.2 通用字段说明
- `id`：节点唯一 ID（pipeline 内唯一）。
- `name`：节点展示名称。
- `type`：节点类型（见下节）。
- `config`：节点运行参数。
- `inputSchema`：输入数据 schema（JSON Schema 子集）。
- `outputSchema`：输出数据 schema（JSON Schema 子集）。
- `runtime.timeoutMs`：节点级超时。
- `runtime.retry`：节点级重试策略（覆盖全局）。
- `ui`：前端布局信息，不参与执行语义。

## 6. 节点类型（MVP）

### 6.1 input
- 用途：流程输入起点。
- 必填 config：无。
- 约束：入度必须为 0。

### 6.2 transform
- 用途：文本/JSON 转换。
- 必填 config：`mode`（`template` | `json_map`）、`mapping`。

### 6.3 http_skill
- 用途：调用外部 HTTP 服务。
- 必填 config：`method`、`url`。
- 可选 config：`headers`、`bodyTemplate`、`authRef`。

### 6.4 python_skill
- 用途：执行 Python 自定义逻辑。
- 必填 config：`handler`（如 `module:function`）。
- 可选 config：`requirements`、`env`。

### 6.5 embedding
- 用途：生成向量（MVP 可做占位或简单实现）。
- 必填 config：`model`、`inputField`。

### 6.6 output
- 用途：流程输出终点。
- 必填 config：无。
- 约束：出度必须为 0。

## 7. 边模型
```json
{
  "id": "edge_1",
  "from": "node_1",
  "to": "node_2",
  "mapping": {
    "payload.text": "input.content"
  },
  "condition": null
}
```

字段说明：
- `id`：边唯一 ID。
- `from` / `to`：起点节点 ID / 终点节点 ID。
- `mapping`：字段映射（sourcePath -> targetPath）。
- `condition`：MVP 固定为 null（条件分支后续扩展）。

## 8. 校验规则（必须）
1. 节点 ID、边 ID 不重复。
2. `from`、`to` 节点必须存在。
3. 不允许自环（`from == to`）。
4. 全图必须无环。
5. 至少存在一个 `input` 和一个 `output`。
6. `input` 节点入度为 0；`output` 节点出度为 0。
7. 节点类型必须在注册表中。
8. 必填 `config` 字段完整。
9. 连线字段映射需满足 schema 兼容（MVP 可先做类型粗校验）。

## 9. 发布与版本语义
- 草稿可多次覆盖保存。
- 发布时生成不可变 `version`（建议 `v{int}`）。
- 执行请求必须指定 `pipelineId + version`。
- 发布后禁止修改节点/连线；修改必须创建新草稿再发布。

## 10. 向后兼容策略
- 顶层 `dslVersion` 预留（当前默认 `1`）。
- 新增字段必须保持向后兼容（默认值可推导）。
- 删除字段需走迁移流程并保留兼容读取期。

## 11. 示例（最小可运行）
```json
{
  "pipelineId": "pl_demo_1",
  "name": "demo",
  "version": "v1",
  "status": "published",
  "settings": {
    "retryPolicy": { "maxAttempts": 1, "backoffMs": 500 },
    "timeoutMs": 120000,
    "failurePolicy": "fail_fast"
  },
  "nodes": [
    { "id": "n_input", "name": "Input", "type": "input", "config": {}, "inputSchema": {}, "outputSchema": {"type":"object"}, "runtime": {"timeoutMs": 1000, "retry": {"maxAttempts":0, "backoffMs":0}}, "ui": {"x": 80, "y": 120}},
    { "id": "n_transform", "name": "Transform", "type": "transform", "config": {"mode":"json_map","mapping":{"text":"$.query"}}, "inputSchema": {"type":"object"}, "outputSchema": {"type":"object"}, "runtime": {"timeoutMs": 5000, "retry": {"maxAttempts":1, "backoffMs":200}}, "ui": {"x": 300, "y": 120}},
    { "id": "n_output", "name": "Output", "type": "output", "config": {}, "inputSchema": {"type":"object"}, "outputSchema": {"type":"object"}, "runtime": {"timeoutMs": 1000, "retry": {"maxAttempts":0, "backoffMs":0}}, "ui": {"x": 520, "y": 120}}
  ],
  "edges": [
    { "id": "e1", "from": "n_input", "to": "n_transform", "mapping": {"payload":"input"}, "condition": null },
    { "id": "e2", "from": "n_transform", "to": "n_output", "mapping": {"output":"input"}, "condition": null }
  ]
}
```

## 12. 实现建议
- 前端：在保存前做本地校验，减少无效请求。
- 后端：发布前进行强校验（最终兜底）。
- 执行引擎：将 DSL 转换为拓扑排序后的执行计划。
