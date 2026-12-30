# CursorDriftLab

多连接 WAL 分页漂移、稳定键集和快照对照。AI 辅助的独立学习项目，仅使用虚构数据，自行编写逻辑与测试，未复制上游实现或素材。

## 参考

[prisma/orm](https://github.com/prisma/orm)，2026-12-30 查阅 GitHub 页面约 47.8k stars。[官方版本 v8.0.1](https://github.com/prisma/orm/tree/v8.0.1) · [上游许可 Apache-2.0](https://github.com/prisma/orm/blob/v8.0.1/LICENSE)。

## 复跑

Python 3.11 标准库。在项目目录运行下列命令。临时 SQLite 库在本次运行结束时清理，无外部服务。

    python main.py
    python main.py insert
    python main.py delete
    python main.py all --size 4 --json
    python -B -m unittest -v

实测 14 项通过。每页 3 行，insert 的 offset 重复 8，delete 的 offset 漏掉仍存在的 7。实时键集在这两例与初始序列一致，快照在 7×3 组条件下均一致。

[Prisma 分页概念文档](https://www.prisma.io/docs/orm/prisma-client/queries/pagination)当前指向 v7 文档。项目直接使用 SQLite，未引入 Prisma。三个独立读连接完成第一页，第四个写连接在页间提交，snapshot 读事务保持打开。键集条件使用 (stamp,id) 严格小于上一页末键，按两列降序。会话随机密钥签名游标并校验版本、范围、页长与字段，不从外部接收游标。

none、insert、delete、anchor、tail、unseen、mixed 分别代表无变化、头插、删除已读首行、删除锚点、尾插、删除未读行和同时头插与删除。missed 以初始集合为准，missed_survivors 只计仍存在的漏读行，extras 表示后来才出现的行，exact 比较完整有序列表。

## 面试追问

1. 为什么不能只按时间戳？相同时间戳跨页时，唯一 ID 提供稳定次序。
2. 键集等于快照吗？tail 会读到新行，unseen 看不到已删除的未读行。只有长读事务固定本次视图。
3. 为什么不总用快照？长事务可能阻碍 WAL 回收。这里是可控交错提交，未测持续负载、排序键更新或跨进程游标续期。

## 公开副本

2026-12-30 开发并发布，原独立仓库提交 d86603ab5a47。参考项目许可仅适用于上游。
