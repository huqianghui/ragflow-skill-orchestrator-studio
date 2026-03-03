# Pre-release Checklist (dev/stage/prod)

本清单用于后续 agent 在发布前执行统一检查，降低“环境可跑、发布失败、回滚困难”的风险。

## 1. 使用方式
- 执行顺序：`dev -> stage -> prod`
- 每项标记：`[ ]` 未完成，`[x]` 已完成
- 必须保留证据：命令输出、截图、日志片段、变更单链接

---

## 2. Dev Checklist（开发环境）

### 2.1 代码与依赖
- [ ] 关键文档与实现一致：`spec/pipeline-dsl.md`、`spec/api-contract.md`、`spec/execution-state-machine.md`
- [ ] 前端依赖安装成功：`cd frontend && npm install`
- [ ] 后端依赖安装成功：`cd backend && pip install -r requirements.txt`
- [ ] 无未解释的版本漂移（package/requirements 与 lock 实际一致）

### 2.2 静态与构建
- [ ] 全仓错误扫描通过（Problems 为空）
- [ ] 前端构建通过：`cd frontend && npm run build`
- [ ] 后端语法编译通过：`cd backend && python -m compileall app`

### 2.3 数据库与迁移
- [ ] `DATABASE_URL` 已配置
- [ ] Alembic 迁移可执行：`cd backend && alembic upgrade head`
- [ ] 新建数据库时可从 0 完成初始化

### 2.4 基础链路验证
- [ ] 后端启动成功：`uvicorn app.main:app --reload --port 8000`
- [ ] 前端启动成功：`cd frontend && npm run dev`
- [ ] `/pipeline` 页面可访问并创建 Pipeline
- [ ] 可保存草稿并发布版本
- [ ] 可触发 run，并在 `/runs` 看到记录

### 2.5 DSL 功能专项
- [ ] 节点属性面板生效（config/runtime/schema 可编辑）
- [ ] 边 mapping 快捷编辑器可用（表单与 JSON 双向转换）
- [ ] DSL 导入回显成功
- [ ] 导入错误可定位到字段路径
- [ ] DSL 导出下载成功

---

## 3. Stage Checklist（预发环境）

### 3.1 发布工件与配置
- [ ] 前端工件来自同一 commit（可追溯）
- [ ] 后端镜像/构建产物来自同一 commit（可追溯）
- [ ] 环境变量已分离且最小化（禁止复用 dev 凭据）
- [ ] `DATABASE_URL`、日志级别、CORS、代理配置符合 stage 规范

### 3.2 数据库安全与一致性
- [ ] 迁移在 stage 可重复执行且无破坏性异常
- [ ] 表结构与模型一致（`pipelines`/`pipeline_versions`/`runs`/`run_nodes`/`run_logs`）
- [ ] 关键约束有效（唯一键、外键）

### 3.3 API 合规与回归
- [ ] OpenAPI 可访问：`/docs`
- [ ] 核心接口回归通过：
  - [ ] `POST /api/v1/pipelines`
  - [ ] `PUT /api/v1/pipelines/{id}/draft`
  - [ ] `POST /api/v1/pipelines/{id}/versions`
  - [ ] `POST /api/v1/runs`
  - [ ] `GET /api/v1/runs`
- [ ] 错误包络一致（`requestId/traceId/error`）

### 3.4 端到端业务流
- [ ] 从空白画布创建 3 节点 pipeline（input -> transform -> output）
- [ ] 发布 `v1` 成功
- [ ] 触发 run 成功并可查询详情
- [ ] 至少验证 1 个失败场景（非法 DSL 或节点参数错误）

### 3.5 可观测与排障
- [ ] 日志包含 `traceId/pipelineId/version/runId`
- [ ] 能通过日志定位一次失败请求
- [ ] 排障文档可用：`spec/agent-troubleshooting-guide.md`

---

## 4. Prod Checklist（生产环境）

### 4.1 发布前门禁
- [ ] Stage 全部通过且有记录
- [ ] 本次发布范围与变更列表已冻结
- [ ] 已定义回滚策略（代码回滚 + DB 回滚/前滚）
- [ ] 关键负责人审批完成（研发/测试/运维）

### 4.2 变更执行
- [ ] 先执行 DB 迁移，再发布后端，再发布前端
- [ ] 发布窗口内有值班与回滚准备
- [ ] 发布后 10-30 分钟重点观察错误率与关键日志

### 4.3 生产验收
- [ ] 健康检查通过：`/api/v1/healthz`、`/api/v1/readyz`
- [ ] 关键链路抽测通过（创建/发布/运行/查询）
- [ ] 无高优先级错误日志持续出现
- [ ] 前端核心页面可访问且交互正常

### 4.4 回滚触发条件（建议）
- [ ] 连续 5 分钟错误率超过阈值
- [ ] 关键链路不可用（创建或运行失败）
- [ ] 迁移后出现不可接受的数据一致性问题

---

## 5. 发布后 24 小时跟踪
- [ ] 每 2-4 小时检查一次错误日志趋势
- [ ] 收集用户反馈与异常案例
- [ ] 形成发布复盘：问题、修复、预防措施

---

## 6. Agent 执行模板（可复制）

```markdown
### Release Validation Report
- Environment: dev/stage/prod
- Commit: <hash>
- Date: <yyyy-mm-dd hh:mm>
- Owner: <agent/user>

#### Checklist Summary
- Passed: <n>
- Failed: <n>
- Blocked: <n>

#### Evidence
- Command outputs:
  - <cmd + result>
- Screenshots/links:
  - <url/path>

#### Blockers
- <issue>
- <impact>
- <mitigation>

#### Go/No-Go
- Decision: Go | No-Go
- Reason: <one paragraph>
```
