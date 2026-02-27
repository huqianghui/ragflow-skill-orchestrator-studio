## Plan: RAGFlow 编排平台 MVP（DRAFT）

目标是先做一个前后端分离、可本地运行的 MVP：以“类似 Azure AI Search Custom Skill 的编排语义”为蓝本，实现自定义 Skill 的可视化 DAG 编排、异步执行、运行监控三件核心能力。基于你已确认的约束（Python 后端、本地部署、前端用 Vue、首版先做语义兼容不做 Azure 直连），建议采用 Vue + LogicFlow（或 X6）+ FastAPI + Celery + Redis + PostgreSQL 的组合，优先保证可交付速度、可调试性和后续扩展到真实连接器的可演进性。

**需求分析（MVP）**
- 业务目标：将多个 Custom Skill 通过 Pipeline 串联，支持保存版本、发布、执行与回溯。
- 核心功能：DAG 画布编排、节点参数配置、执行触发、节点级状态与日志查看、失败重试。
- 非功能要求：本地一键启动、可观测（trace/log）、幂等与重试策略、基础权限（先单租户轻 RBAC）。
- 首版非目标：多租户隔离、复杂调度策略（如事件驱动分支编排）、Azure 生产级直连器。

**技术选型**
- 前端：Vue 3 + TypeScript + Vite + Pinia + Vue Router + LogicFlow（优先）/AntV X6 + Element Plus。
- 后端：FastAPI + Pydantic + SQLAlchemy + Alembic + Celery + Redis + PostgreSQL。
- 可观测：OpenTelemetry + Prometheus + Grafana + Loki（MVP 可先日志+trace，指标后补）。
- 交付与运行：Docker Compose（frontend、api、worker、redis、postgres、observability）。

**Steps**
1. 定义产品与接口契约：完成 docs/prd-mvp.md、docs/api-contract.md、docs/pipeline-dsl.md，冻结节点模型、DAG 校验规则、执行状态机。
2. 搭建后端骨架：创建 backend/app/main.py、backend/app/api、backend/app/core、backend/app/models、backend/app/schemas、backend/alembic。
3. 实现执行引擎：在 backend/app/execution 建立任务分发、拓扑执行、重试/超时、execution_id 幂等；Celery worker 放在 backend/worker。
4. 构建前端编排器：在 frontend/src/pages/pipeline 实现画布、节点面板、发布与运行入口；状态与日志页放在 frontend/src/pages/runs。
5. 打通端到端链路：完成 Pipeline CRUD、发布版本、触发执行、节点日志回传；对接“Custom Skill 风格”输入输出契约。
6. 加入可观测与审计：在 backend/app/observability 统一 trace_id/log schema，在 docs/operations.md 定义故障排查路径。
7. 本地交付与示例：提供 docker-compose.yml、Makefile、examples/sample-pipelines 与 README.md 的快速启动流程。

**Verification**
- 本地启动：compose 启动后，验证前端可创建并发布 pipeline，后端可触发执行并查看节点日志。
- API 验证：覆盖 Pipeline CRUD、发布、执行、查询运行状态与重试接口。
- 执行验证：构造成功、超时、失败重试三种用例，确认状态流转与日志完整。
- 稳定性验证：并发触发 20-50 个执行实例，检查队列堆积、幂等与重复执行风险。

**Decisions**
- 决策 1：前端采用 Vue 方案，优先贴合你的偏好并降低团队切换成本。
- 决策 2：后端统一 Python，Skill 与编排引擎同栈，减少跨语言通信复杂度。
- 决策 3：首版做 Azure Custom Skill 语义兼容，不做 Azure 服务直连，先验证产品闭环与可用性。
