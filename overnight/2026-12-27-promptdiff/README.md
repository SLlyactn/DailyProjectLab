# PromptDiff · 提示词回归台

在固定响应集上对照两版提示词，检查格式、事实与逐例回归，生成 HTML 报告。

## 运行与核对

先运行 `node compare.js --html sample.html` 生成本地报告，再打开 `sample.html`，勾选「只看新增回归」，只剩 Q01。点击展开可查看实际渲染的提示词。基线、候选均通过 2/4，Q01 新增错误恰好被 Q02 的修复抵消。

在目录下使用 Node 20+，无需安装依赖。

```powershell
node compare.js
node compare.js --suite suite.json --json
node compare.js --html review.html
node compare.js --gate
node --test test.js
```

--json 使用 Unicode 转义，方便 PowerShell 跨代码页读取，可接 `| ConvertFrom-Json`。--html 只写新文件，重跑请换名。--gate 在有新增回归时退出 1，持续失败不触发。输入错误或文件已存在时退出 2，其余情况退出 0。可选的 Windows 测试 `python check_browser.py` 通过本机临时回环服务和独立 Edge 配置验证临时生成报告的筛选、展开（Python 3.11、默认路径 Edge）。

## 机制与边界

参考 Promptfoo 的声明式对照评估。suite.json 包含两套提示词模板与 4 组虚构展馆对话。每题 baseline、candidate 是固定的模拟响应字符串。真实运行的部分包括模板填充、JSON 解析、字段检查、关键词匹配、版本差异分类、退出码和静态报告。不请求模型，单改提示词不会改变模拟响应。这里的事实检查是预标注词项匹配，无法判断语义、同义改写或否定语境。

复制 suite.json，将 Q01 的 candidate 字符串替换为该题 baseline 的值，用 --suite 传入修改版，再加 --gate。预期退出 0，同时仍能看到 Q04 持续失败。用 --html 生成新报告，避免将原样例当作实时结果。

## 面试讨论

1. 配对比较能识别均值掩盖的逐例退步。真实评估还要控制数据集版本、采样和模型版本。
2. 结构断言先于内容断言。无效 JSON 无法可靠取字段，合法 JSON 也可能缺少关键事实。
3. 将输入错误和模型退步分配到独立退出码，流水线可分别处理误配置与质量门禁。

## 来源与许可

参考 [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) 的公开设计。北京时间 2026-12-27 01:07–01:08 查阅 GitHub 仓库页面，显示 28,895 星，观察到的默认分支[提交 9c63098f](https://github.com/promptfoo/promptfoo/commit/9c63098f1b0f234de965f9ac3ac4e2b376a1443f) 时间为 2026-12-26 11:26:13 UTC。[该提交的 LICENSE](https://github.com/promptfoo/promptfoo/blob/9c63098f1b0f234de965f9ac3ac4e2b376a1443f/LICENSE) 为 MIT。星标和日期是上游快照，不代表本项目表现或 Trending 排名。

这是使用 OpenAI Codex 辅助独立编写的学习实现，仅参考机制，未引入上游代码、资产或历史。上游许可仅描述上游。本练习未另行授予开源许可。


原项目开发于 2026-12-27，独立仓库提交 85f898b1。本学习副本于 2026-12-27 公开。
