---
title: "事务与重试"
description: "MULTI、EXEC、WATCH、提交结果，以及客户端何时可以重试。"
weight: 40
icon: fa-solid fa-right-left
---

SQL 调用方与 Redis 线协议客户端共享相同的 PostgreSQL 存储表与 WAL，但进入事务的边界不同。

## MULTI、EXEC 与 WATCH {#multi}

`MULTI` 在 Go 网关内开启命令队列，`EXEC` 则在单个 PostgreSQL `READ COMMITTED` 事务中一次性执行队列中的全部命令。处于空闲 `MULTI` 或 `WATCH` 状态的客户端连接不会在后台长持打开的 PostgreSQL 事务。

{.wide}
| 错误或冲突情形 | `EXEC` 时的处理行为 |
| --- | --- |
| 排队阶段遇到未知命令或参数个数错误 | 队列记录语法错误，`EXEC` 直接放弃执行并返回 `-EXECABORT Transaction discarded because of previous errors.`。 |
| `EXEC` 执行期间遇到 Redis 运行时错误（如 `WRONGTYPE`） | `EXEC` 回复数组的对应槽位返回错误帧；队列中的其余命令继续执行并提交，与 Redis 行为一致。 |
| 被 `WATCH` 的键在 `EXEC` 前发生变更 | `EXEC` 返回空数组回复（RESP2 为 `*-1\r\n`，RESP3 为 `_\r\n`），不执行任何写入。 |
| PostgreSQL 引擎级错误（如死锁或工作区超限） | 整个 PostgreSQL 事务回滚，不会残留部分生效的 `EXEC` 修改。 |

- **监视已存在与不存在的键：** `WATCH` 在 `redis._watch` 表中登记键摘要。即便其他客户端先创建再删除一个原本不存在的被监视键（或修改后再改回原值），行级触发器仍会记录版本变化并使 `EXEC` 检测到冲突。
- **确定性时间与阻塞唤醒：** 单次 `EXEC` 队列内的所有命令使用同一个时间戳判定键过期；等待相关键的阻塞客户端在整个 `EXEC` 队列执行完毕后观察最终提交结果。

## SQL 事务 {#sql}

在 `BEGIN ... COMMIT` 块内多次调用 `redis.command` 与 `redis.command_bin` 会加入调用方同一个外层 SQL 事务：

- 关系表业务行、Redis 键值修改，以及排队的 Pub/Sub、Tracking 与阻塞唤醒通知会原子地一起提交或回滚。详见 [SQL 回滚教程](/docs/redis/tutorial/sql-rollback/)。
- 仅支持 `READ COMMITTED` 事务隔离级别。在 `REPEATABLE READ` 或 `SERIALIZABLE` 下调用 `redis.command` 会返回显式错误，因为内核在锁等待后需要读取最新快照。
- 若并发事务以不同顺序交叉持有 SQL 行锁与 Redis 键锁，可能触发 PostgreSQL 死锁。PostgreSQL 会以 SQLSTATE `40P01` 中止其中一个参与者，应用应在事务边界处理死锁重试。

## 处理响应丢失（结果未知 `UNKNOWN`） {#unknown}

当客户端发送非幂等写入命令（如 `INCR`、`LPOP`、`PUBLISH`、`XADD`、`EXEC`）后，若在收到回复前发生网络断连或超时，底层的 PostgreSQL 事务可能已经提交。重新建连并执行 `PING` 只能证明新连接可用，无法得知上一次写入是否已经生效。

- **网关行为：** 当连接状态变得不确定（读写超时、PostgreSQL 链路中断或输出缓冲超限）时，网关会直接关闭客户端套接字并退役后端连接，绝不自动重放命令。
- **客户端库默认重试陷阱：** 许多 Redis 客户端库默认启用自动重试。在 Linux 安装版验收测试（提交 `aade9dfa0`，2026-10-15）中，`redis-py` 6.4.0 默认允许 3 次重试，当丢弃已提交 `INCR` 的回复帧时，客户端自动重发写入导致计数变为 `2`；显式配置 `Retry(NoBackoff(), 0)` 后才只发送一次并抛出连接异常，交由调用方判定 `UNKNOWN` 状态。即便关闭连接重试，`redis-py` 的 `Redis.transaction()` 辅助函数在 `EXEC` 回复丢失时仍可能捕获异常并重复执行回调。
- **安全重试模式：** 对于非幂等操作，应关闭客户端自动重试并在重试前查询键值或业务状态，或者在同一事务中记录幂等请求 ID / 发件箱行（见[事务发件箱教程](/docs/redis/tutorial/outbox/)）。
