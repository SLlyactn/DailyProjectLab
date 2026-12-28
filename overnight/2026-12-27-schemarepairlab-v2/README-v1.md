# SchemaRepairLab · 严格 JSON 校验与反馈重试

AI 辅助学习复刻。参考 [567-labs/instructor](https://github.com/567-labs/instructor) 的公开说明，版本锚点 [v1.18.0 / b01fff4](https://github.com/567-labs/instructor/releases/tag/v1.18.0)，上游许可证 MIT。独立编写练习代码，未复制上游源码、权重或数据，不代表上游项目。

## 本地运行

进入本目录，使用 Python 3.11 标准库。默认样例完全合成，离线执行。

```powershell
python main.py
python main.py clean --retries 0
python -m unittest -v
```

固定工单只允许 title（1–60 个字符且非全空白）与 priority（1–5 的整数）。默认先产生破损 JSON，再产生字符串优先级，第三次根据错误反馈改为整数。第二条命令直接成功。用 python main.py stuck --retries 1 观察两次失败后退出码 1 与错误记录。

## 已知限制与面试题

仅实现一种扁平结构，模拟器按错误类型返回固定数据，不接 API，也未实现通用 JSON Schema。为什么不能只用 isinstance(x, int)？Python 的布尔值也是整数的子类，会误收 true。为什么限制重试？持续错误会浪费调用预算，耗尽后应让调用方明确看到失败。
