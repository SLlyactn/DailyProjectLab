# DailyProjectLab

每次选一个开源项目中的具体功能，独立写一个可运行的小实验。按日期分目录，记录参考资料、验证方法和适用范围。使用 AI 辅助开发，只提交实际完成的代码与文档。

| 日期 | 项目 | 实验问题 |
| --- | --- | --- |
| 2026-12-25 | [订单查询体检台](./2026-12-25-order-query-lab/) | 300 条订单只有 4 家承运商，为什么会执行 301 次 SQL？ |
| 2026-12-26 | [Context Budget Lab](./2026-12-26-context-budget-lab/) · [Headroom](https://github.com/headroomlabs-ai/headroom) | 合成日志可逆折叠后从 1331 降至 242 个 UTF-8 字节，如何保留错误与顺序？仅测字节，未测 token 或费用。 |
| 2026-12-27 | [ETag Lab](./2026-12-27-etag-lab/) · [Werkzeug](https://github.com/pallets/werkzeug) | 复查模型目录时，为什么 304 的响应体为空，客户端仍能读到输出上限？ |

## 独立练习公开副本

以下项目均于 2026-12-27 开发并公开，使用虚构数据。原仓库的提交号与参考许可见各自 README。

| 项目 | 参考来源 | 试验内容 |
| --- | --- | --- |
| [GateTrace](./overnight/2026-12-27-gatetrace/) | [LangGraph](https://github.com/langchain-ai/langgraph) | 在写入前暂停，确认、拒绝或拦截越权操作，导出事件轨迹。 |
| [PromptDiff](./overnight/2026-12-27-promptdiff/) | [Promptfoo](https://github.com/promptfoo/promptfoo) | 对照两版固定响应，找出总通过数相同时被掩盖的逐题回归。 |
