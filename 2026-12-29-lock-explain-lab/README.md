# LockExplainLab · 依赖锁定与冲突解释

2026-12-29 · AI 辅助原创学习练习

灵感来自 Python 包管理器 [astral-sh/uv](https://github.com/astral-sh/uv) 的依赖解析与锁定校验。参考 [uv 0.14.0 发布说明](https://github.com/astral-sh/uv/releases/tag/0.14.0)（2026-12-17）和 [项目许可证](https://github.com/astral-sh/uv/blob/main/docs/reference/policies/license.md)（MIT OR Apache-2.0）。本代码独立实现教学算法，没有复制上游源码、商标或素材，也不实现 uv 实际使用的 PubGrub。

## 运行

Python 3.10+，标准库即可；纯离线合成目录，不访问 PyPI、安装或运行任何包。

```sh
python -B lab.py backtrack
python -B lab.py conflict
python -B lab.py cycle
python -B -m unittest -v
```

第一个场景先试 notebook 2.0.0，因为 renderer 和 arraylib 约束不相容而回溯到 1.0.0，最终解析成功，锁定校验通过。第二个场景展示不可满足的相互矛盾依赖，各出错约束附带来源（正常演示退出码 2）。第三个场景展示循环依赖如何在分配后验证，不无限递归。

## 机制

- 整数三段版本、有限约束交集；先选可行版本最少的包、优先较新版本，冲突就回溯，返回结构化 try/conflict/backtrack 轨迹。
- 明确区分无解和搜索预算不足，预算不足时不声称不存在解。
- 锁定文件记录版本和所选元数据的规范化摘要，重新校验时不悄悄升包；检查缺失版本、不可达多余项、约束违背与依赖元数据漂移。增加未选中新版本不会破坏已有锁定。
- 不实现 PEP 440、PEP 508、条件标记、多平台解算、PubGrub 学习冲突、存储或安全认证；摘要仅用于检测本示例输入变化，不是签名或防篡改保证。有限目录仅用于教学，不推荐替代真实包管理器。

## 面试追问

1. 为什么贪心选最高版本可能失败？举出 notebook/renderer 的传递约束冲突。
2. 为什么预算耗尽和确定无解必须区分？后者意味着有限搜索空间已穷尽。
3. 锁定文件与依赖声明的区别是什么？锁定保证固定输入下的具体版本，而声明保留约束和选择空间；两个都需要验证。
