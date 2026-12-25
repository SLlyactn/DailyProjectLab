# 订单查询体检台 · Order Query Lab

同一批 300 条虚构订单，每条通过非空外键关联一家虚构承运商。切换列表大小，观察 Django ORM 如何读取承运商名称。

## 在本地运行

在本目录打开 PowerShell，使用 Python 3.11。首次运行依次执行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:18765 --noreload
```

打开 [本地页面](http://127.0.0.1:18765/)，点 300，再点 JOIN 查看 INNER JOIN 语句。切回懒加载，比较第二条 SQL。之后只需执行最后一条命令。按 Ctrl+C 停止服务。

| 首屏行数 | 懒加载 SQL | JOIN SQL | 有序结果 |
| ---: | ---: | ---: | --- |
| 1 | 2 | 1 | 一致 |
| 30 | 31 | 1 | 一致 |
| 300 | 301 | 1 | 一致 |

[查询实现](lab/queries.py) 每次新建 QuerySet，按主键升序截取前 N 行，逐行读取订单号与 carrier.name。[测试](lab/tests.py) 对比完整有序元组列表，并用 assertNumQueries 检查列表读取预算。种子由迁移生成，在计数范围之外。

## 面试追问

**1. 为什么只有四家承运商也会出现 N+1？**

首次查询只拿到订单及外键值。每个订单实例各自缓存关联对象，另一条订单即使引用同一家承运商，首次访问时仍会再查询。于是读取 N 条订单共执行 1 + N 次 SQL。

**2. select_related 和 prefetch_related 怎么选？**

这里每条订单只对应一家承运商，`select_related('carrier')` 可以在一次 JOIN 中取齐字段。反向一对多或多对多适合用 prefetch_related 分批查询，再由 Python 关联，避免把主表行展开多次。

**3. 页面选 JOIN 后整个请求只发一条 SQL 吗？**

页面始终跑两组来核对结果，切换只决定展示哪组明细。30 行时测试客户端整个请求共执行 32 条，其中 JOIN 组占 1 条。这里使用切片，若引入分页器计算总页数，COUNT 也可能产生额外查询。

## 来源与限制

灵感来自 [Django Debug Toolbar](https://github.com/django-commons/django-debug-toolbar) 的 [SQL 面板](https://django-debug-toolbar.readthedocs.io/en/latest/panels.html#sql)（[上游 BSD-3-Clause 许可证](https://github.com/django-commons/django-debug-toolbar/blob/main/LICENSE)）。参考 [Django 5.2 QuerySet 文档](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-related)，独立实现查询计数与对照展示，未复制上游代码。

AI 辅助编写代码、测试与文档。仅在本地 SQLite 和虚构数据上验证，未测并发、生产数据库或延迟。查询次数无法直接换算成速度提升。页面会展示 SQL，仅供本机学习。
