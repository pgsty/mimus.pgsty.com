---
title: "请求处理路径"
description: "从一个 RESP 帧到一次已提交的 PostgreSQL 事务，再回到客户端。"
weight: 10
icon: fa-solid fa-route
---

对于 `MULTI` 之外的普通数据命令，网关在一个 PostgreSQL 事务内调用扩展，并在收到 PostgreSQL 的提交确认后才向客户端写出 RESP 回复。

## 普通命令处理顺序 {#ordinary}

1. 网关解析收到的 RESP2 或 RESP3 帧，并检查请求头与参数大小配额。
2. 网关从当前认证身份对应的连接池中取出一条 PostgreSQL 连接。
3. `pg_redis` 扩展校验函数归属与角色权限（`redis._read()`、`redis._write()`、`redis._admin()`），并获取所需的库级锁和键级锁。
4. 扩展获取当前快照，对 `redis.*` 表执行 C 命令处理器。
5. PostgreSQL 提交事务（当 `synchronous_commit = on` 时包含 WAL 刷盘）。
6. 收到表示提交成功的 `ReadyForQuery` 后，网关向客户端发送 RESP 回复，并在将后端连接归还连接池前完成会话复位。

如果网关无法确认事务提交或无法完成连接复位，会同时关闭客户端与后端连接，且绝不重放该命令。

## 普通 GET 与 SET 的快速路径 {#single-call}

普通 `GET` 与不带附加选项的普通 `SET` 使用私有入口 `redis._dispatch_single`：

- 符合条件的请求无需获取其他写命令使用的数据库级排他锁，而是获取库级共享锁加键级排他锁，并将键锁持有至事务提交或回滚。
- 若执行过程中需要跨键协调（如涉及共享整数对象、过期处理、缓存失效通知或唤醒阻塞客户端），扩展会丢弃已缓存的查找结果并切换回标准排他锁路径。
- 公开的 SQL 接口（`redis.command` 与 `redis.command_bin`）直接加入调用方的 SQL 事务，不使用仅供网关调用的单次快速入口。

## 协议流水线与池化连接复位 {#sql}

在 PostgreSQL 线协议上，网关将业务命令调用与连接复位调用（`redis._pool_reset()`）合并到同一次网络刷写中发送，同时保持两者具有独立的事务边界：

- 在已完成能力校验的连接上，普通 `GET`/`SET` 分发与 `redis._pool_reset()` 使用 PostgreSQL `FunctionCall` 消息，各自返回独立的 `ReadyForQuery` 帧。
- 第一个 `ReadyForQuery` 必须报告事务空闲状态（`I`），网关才向 Redis 客户端发出业务回复。若暂定结果帧之后紧跟提交错误，网关会丢弃该回复、关闭两端连接，并报告结果未知错误。
- 第二个 `ReadyForQuery` 确认 `redis._pool_reset()` 已清理全部会话级状态（临时设置、咨询锁、通知监听与执行上下文）并返回二进制 `true`。
- 若业务事务已确认提交，但随后的复位步骤失败，网关保留已发出的业务成功回复，并直接销毁该后端连接，不再放回连接池。
