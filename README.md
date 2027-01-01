# DailyProjectLab

每次选一个开源项目中的具体功能，独立写一个可运行的小实验。按日期分目录，记录参考资料、验证方法和适用范围。使用 AI 辅助开发，只提交实际完成的代码与文档。

| 日期 | 项目 | 实验问题 |
| --- | --- | --- |
| 2026-12-25 | [订单查询体检台](./2026-12-25-order-query-lab/) | 300 条订单只有 4 家承运商，为什么会执行 301 次 SQL？ |
| 2026-12-26 | [Context Budget Lab](./2026-12-26-context-budget-lab/) · [Headroom](https://github.com/headroomlabs-ai/headroom) | 合成日志可逆折叠后从 1331 降至 242 个 UTF-8 字节，如何保留错误与顺序？仅测字节，未测 token 或费用。 |
| 2026-12-27 | [ETag Lab](./2026-12-27-etag-lab/) · [Werkzeug](https://github.com/pallets/werkzeug) | 复查模型目录时，为什么 304 的响应体为空，客户端仍能读到输出上限？ |
| 2026-12-28 | [RenderReceiptLab](./2026-12-28-render-receipt-lab/) · [Celery](https://github.com/celery/celery) | 视频生成已受理却超时，怎样按原意图对账，区分重复提交和新尝试？ |
| 2026-12-29 | [LockExplainLab](./2026-12-29-lock-explain-lab/) · [uv](https://github.com/astral-sh/uv) | 从传递依赖冲突回溯到可行版本，区分无解与预算不足，复查锁定元数据。开发于 12 月 29 日，2026-12-29 发布。 |
| 2026-12-30 | [AlertWindowLab](./2026-12-30-alert-window-lab/) · [Prometheus](https://github.com/prometheus/prometheus) | 用合成队列深度回放告警，比较触发等待和恢复保持如何影响开启与解除时刻。 |
| 2026-12-31 | [ReservoirAuditLab](./2026-12-31-reservoir-audit-lab/) · [DuckDB](https://github.com/duckdb/duckdb) | 数据流长度未知时怎样均匀抽取固定行数？穷举抽签路径检查每种组合。 |
| 2027-01-01 | [JoinBudgetLab](./2027-01-01-join-budget-lab/) · [pandas](https://github.com/pandas-dev/pandas) | 在内连接前识别重复键，比较空键策略并检查输出行数预算。 |

## 独立练习公开副本

GateTrace 和 PromptDiff 于 2026-12-27 开发并公开。下列项目使用虚构数据。原仓库的提交号与参考许可见各自 README。

| 项目 | 参考来源 | 试验内容 |
| --- | --- | --- |
| [GateTrace](./overnight/2026-12-27-gatetrace/) | [LangGraph](https://github.com/langchain-ai/langgraph) | 在写入前暂停，确认、拒绝或拦截越权操作，导出事件轨迹。 |
| [PromptDiff](./overnight/2026-12-27-promptdiff/) | [Promptfoo](https://github.com/promptfoo/promptfoo) | 对照两版固定响应，找出总通过数相同时被掩盖的逐题回归。 |

### 2026-12-28 发布的升级版

| 项目 | 参考来源 | 试验内容 |
| --- | --- | --- |
| [QualityOpsDesk v2](./overnight/2026-12-28-qualityopsdesk-v2/) | [Jenkins](https://github.com/jenkinsci/jenkins) | 对照两轮运行，区分缺陷修复与门槛调整。 |
| [SchemaRepairLab v2](./overnight/2026-12-27-schemarepairlab-v2/) | [Instructor](https://github.com/567-labs/instructor) | 逐轮检查模拟结构化输出，复验修复结果与重试预算。 |

### 2026-12-29 发布的独立练习

以下两个项目均于 2026-12-28 开发，使用合成样例。

| 项目 | 参考来源 | 试验内容 |
| --- | --- | --- |
| [GameStateQA · 渡隙](./overnight/2026-12-28-gamestateqa/) | [GUT](https://github.com/bitwes/Gut) | 重放同一串操作，定位护盾过期的首个状态差异。 |
| [IndexPulse v2](./overnight/2026-12-28-indexpulse-v2/) | [LlamaIndex](https://github.com/run-llama/llama_index) | 对照段落检索和逐行原文核验，复现写入失败后的事务回滚。 |

### 2026-12-30 发布的独立练习

| 项目 | 参考来源 | 试验内容 |
| --- | --- | --- |
| [DatasetLeakCheckLab](./overnight/2026-12-30-dataset-leak-check-lab/) | [scikit-learn](https://github.com/scikit-learn/scikit-learn) | 找出跨切分重复、组泄漏和时间问题，预览隔离后的样本分布。 |
| [CursorDriftLab](./overnight/2026-12-30-cursor-drift-lab/) | [Prisma](https://github.com/prisma/orm) | 在两页读取之间插入或删除数据，比较偏移量、键集与读快照。 |

### 2026-12-31 发布的独立练习

| 项目 | 参考来源 | 试验内容 |
| --- | --- | --- |
| [FeatureAsOfLab](./overnight/2026-12-30-feature-as-of-lab/) | [Feast](https://github.com/feast-dev/feast) | 按事件时间和可见时间回放迟到、更正及撤回，识别未来信息泄漏。 |
| [TestOrderIsolationLab](./overnight/2026-12-30-test-order-isolation-lab/) | [pytest](https://github.com/pytest-dev/pytest) | 枚举六项操作的执行顺序，缩短能复现失败的前缀，再用状态隔离对照。 |

### 2027-01-01 发布的独立练习

[PartReplayLab](./overnight/2027-01-01-part-replay-lab/) · [Hypothesis](https://pypi.org/project/hypothesis/6.179.0/) · 回放 1554 条合成分片请求路径，检查重试、冲突与完成状态。
