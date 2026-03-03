# Execution State Machine（MVP）

- 版本：v0.1
- 状态：Draft
- 目标：定义 Pipeline Run 与 Node Run 的状态流转、事件、重试与超时语义。

## 1. 术语
- `Run`：一次 pipeline 版本执行实例。
- `NodeRun`：某个节点在某次 Run 内的执行实例。
- `Attempt`：节点重试计数，从 1 开始。

## 2. Run 状态机

### 2.1 状态集合
- `queued`
- `running`
- `succeeded`
- `failed`
- `canceled`（MVP 预留）

### 2.2 状态流转
- `queued -> running`：worker 开始调度。
- `running -> succeeded`：全部必需节点成功。
- `running -> failed`：任一关键节点最终失败（fail_fast）。
- `queued|running -> canceled`：收到取消请求（MVP 可先不开放接口，内部预留）。

### 2.3 非法流转
- 终态（`succeeded/failed/canceled`）不得再变更为非终态。
- 不允许 `queued -> succeeded` 跳转。

## 3. NodeRun 状态机

### 3.1 状态集合
- `pending`
- `running`
- `succeeded`
- `failed`
- `skipped`（MVP 预留）

### 3.2 状态流转
- `pending -> running`：满足依赖且被调度。
- `running -> succeeded`：节点任务正常完成。
- `running -> failed`：节点执行异常/超时。
- `failed -> pending`：触发重试且未超过最大尝试次数。
- `pending -> skipped`：仅在后续条件分支启用时使用（MVP 不触发）。

### 3.3 非法流转
- `succeeded` 不可回退。
- `failed` 且超出重试后不可再回到 `pending`。

## 4. 事件模型
每次状态变更必须产生事件日志：
- `RUN_CREATED`
- `RUN_STARTED`
- `RUN_FINISHED`
- `NODE_SCHEDULED`
- `NODE_STARTED`
- `NODE_SUCCEEDED`
- `NODE_FAILED`
- `NODE_RETRY_SCHEDULED`

事件字段（最小集合）：
- `eventId`
- `timestamp`
- `pipelineId`
- `version`
- `runId`
- `nodeId`（Run 级事件可空）
- `attempt`
- `traceId`
- `payload`

## 5. 重试策略

### 5.1 优先级
- 节点级 `runtime.retry` 覆盖全局 `settings.retryPolicy`。

### 5.2 规则
- `maxAttempts = 0` 表示不重试（仅首次尝试）。
- 总尝试次数 = 1 + maxAttempts。
- 重试间隔可采用指数退避：
  - `delay = backoffMs * 2^(attempt-1)`（可设上限）。

### 5.3 失败终止
- 达到最大尝试次数仍失败，节点进入最终 `failed`，Run 进入 `failed`（fail_fast）。

## 6. 超时语义
- 节点超时：超过 `node.runtime.timeoutMs` 即判定节点失败。
- 全局超时：超过 `pipeline.settings.timeoutMs`，Run 直接失败并终止未执行节点。

## 7. 幂等语义
- `executionId` 用于请求级幂等。
- `runId + nodeId + attempt` 唯一约束，防止重复写入状态。
- Worker 需支持“至少一次投递”下的去重处理。

## 8. 调度语义（DAG）
- 先进行拓扑排序，维护入度计数。
- 仅当节点所有前置依赖均 `succeeded` 才可进入调度。
- MVP 默认串行或有限并行（可配置 worker 并发）。

## 9. 可观测性要求
每条日志至少包含：
- `traceId`
- `pipelineId`
- `version`
- `runId`
- `nodeId`（节点日志）
- `attempt`
- `status`
- `durationMs`（完成事件）

## 10. 失败分类（建议）
- `VALIDATION_ERROR`：输入/配置非法
- `TIMEOUT_ERROR`：执行超时
- `NETWORK_ERROR`：网络失败
- `DEPENDENCY_ERROR`：下游依赖故障
- `INTERNAL_ERROR`：未知内部异常

## 11. 伪流程（MVP）
1. API 创建 Run（`queued`）。
2. Worker 拉取任务，Run -> `running`。
3. 调度可执行节点：`pending -> running`。
4. 节点成功：`running -> succeeded`；释放后继节点。
5. 节点失败：判断是否重试；是则 `failed -> pending`，否则 Run -> `failed`。
6. 所有关键节点成功后，Run -> `succeeded`。

## 12. 测试用例（最小）
- Case 1：三节点全成功，Run 最终 `succeeded`。
- Case 2：中间节点失败一次后重试成功，Run `succeeded`。
- Case 3：中间节点持续失败超过重试次数，Run `failed`。
- Case 4：节点超时触发失败，Run `failed`。
- Case 5：重复 executionId 请求返回同一 Run（幂等）。
