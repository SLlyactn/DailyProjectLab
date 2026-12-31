# TestOrderIsolationLab · Wave-09

仅用 Python 3.11 标准库。从本目录运行，无安装、端口、窗口或外部服务。仅处理内置合成数据。

```powershell
python -B lab.py
python -B lab.py --isolated --json --ci
python -B lab.py --sample 32 --seed 42 --json --ci
python -B -m unittest -v
```

默认运行完整演示，退出 0。添加 --ci 后发现异常返回 1，参数错误返回 2。JSON 结果直接写到标准输出。

## 复现实验

六个固定用例先单独验证，再枚举 720 种无重复执行顺序。每个排列都重建上下文，默认同一排列内共享状态。--isolated 为每条用例提供独立上下文。--sample 1 到 720 支持无放回抽样，--seed 控制随机种子。

|条件|失败排列|
|---|---:|
|共享|316 / 720|
|逐例隔离|0 / 720|
|抽样 32，种子 42|17 / 32|

header 受 translate 留下的语言影响，失败 240 次。render 需要 enable_cache 和 preview 同时留下状态才失败，共 120 次。restore 能清除两类污染。每个失败用例首次出现时，从较短子序列开始复跑其前缀。JSON 的 witnesses 包括原始排列、保持相对顺序的最短污染前缀和复现前后状态。可用 python -B -c "import lab; print(lab.replay(['enable_cache','preview','render']))" 单独核对。

## 面试问答

- 240 加 120 为何超过 316？44 种排列同时出现两项失败，按排列计数只算一次。
- 为什么不只做两两顺序比较？单独启用缓存或预览均不会触发渲染缺陷，污染可能来自多条用例。
- 最短复现有何局限？只保证在首次失败的有序前缀中最短。全排列为阶乘规模，前缀子序列搜索最坏指数规模。抽样仍先物化排列，仅适用于固定小样本。

借鉴 pytest 夹具作用域。该程序只模拟六个确定性状态操作，未加载 pytest 插件或用户测试，不能推断真实项目的偶发失败概率。

## 来源与归属

AI 辅助设计、编码和测试。机制参考 [pytest-dev/pytest 9.2.0](https://github.com/pytest-dev/pytest/releases/tag/9.2.0)、[官方文档](https://docs.pytest.org/en/stable/how-to/fixtures.html)、[上游许可 MIT](https://github.com/pytest-dev/pytest/blob/9.2.0/LICENSE)。原创教学实现，不复制源码或资产，未安装、运行上游或验证兼容性。

2026-12-30 开发，2026-12-31 公开副本，原提交 2707f3736f0e4fb803e4d3de3fa057cbeeb4368b。
