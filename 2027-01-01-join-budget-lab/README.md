# JoinBudgetLab · 关联前检查

两张各 5 行的表为何得到 9 行？本实验对单列字符串键和 None 做内连接预检，先核对唯一性，再估计输出行数并报告贡献最大的键。合成样例内置于 lab.py。

## 运行

Python 3.12 标准库，在本目录执行。

```sh
python3 -B lab.py
python3 -B lab.py --mode m:m --ci
python3 -B lab.py --mode m:m --nulls skip --ci
python3 -B -m unittest -v
```

默认要求右侧唯一，预算 8 行。A 贡献 3×2 行，B 贡献 1 行，空键贡献 2 行。右侧 A 和空键重复。第二条命令允许多对多，仍因 9 行超预算退出 1。第三条先从两侧排除空键，剩下 7 行，退出 0。只有 --ci 会因业务检查失败返回 1，参数错误返回 2。

## 设计与面试三问

1. **如何避免直接生成巨大的结果？** 对每个键的左右频数求积再求和。散列表平均时间 O(n+m)，空间与不同键数成正比。并列最大时取左表先出现的键。预算按行数计，不能估算宽列的内存。
2. **只检查匹配上的键够吗？** 唯一性约束针对过滤后的整侧数据。右侧未匹配的重复键也会违反 m:1。1:1 检查两侧，1:m 只检查左侧。
3. **空键为什么影响对账？** pandas 合并可以匹配两侧缺失键。skip 模式在检查前丢弃空键，用于对照普通 SQL 等值内连接的行数语义。它也改变了唯一性检查范围。

10 项测试含 1458 组嵌套循环对照。仅验证内置 Python 键，未覆盖多列、NaN、类型转换、外连接或生产数据。

## 来源

参考 [pandas v3.0.0](https://github.com/pandas-dev/pandas/tree/v3.0.0) 的 [merge validate](https://pandas.pydata.org/docs/reference/api/pandas.merge.html)，[上游 BSD-3-Clause](https://github.com/pandas-dev/pandas/blob/v3.0.0/LICENSE)。AI 辅助独立实现，未复制上游源码，未运行 pandas。预算、最大贡献键和退出策略是本实验扩展。
