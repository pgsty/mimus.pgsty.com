---
title: "SQL 接口"
description: "redis.command、redis.command_bin、阻塞与 Pub/Sub 会话、错误与保存点。"
weight: 30
icon: fa-solid fa-database
---

`pg_redis` 扩展在 `redis` schema 下提供一组 SQL 函数，使 PostgreSQL 事务、存储过程与触发器能够与关系表在同一个事务中执行 Redis 命令。所有函数均以 `bytea` 形式返回标准 RESP 线协议回复。

分步操作示例请参阅 [SQL 回滚](/docs/redis/tutorial/sql-rollback/)、[二进制键与值](/docs/redis/tutorial/binary-data/)以及[事务发件箱](/docs/redis/tutorial/outbox/)。

## 命令函数 {#commands}

{.wide}
| 函数签名 | 参数说明 | 行为描述 |
| --- | --- | --- |
| `redis.command(text[], integer DEFAULT 0)` | `text[]` 形式的命令词与参数，以及逻辑库编号（`0..15`） | 执行单条命令，以 `bytea` 返回 RESP2 回复。 |
| `redis.command_bin(bytea[], integer DEFAULT 0)` | `bytea[]` 形式的命令词与参数，以及逻辑库编号（`0..15`） | 二进制安全入口，支持包含 `NUL`（`\x00`）字节或非 UTF-8 的数据，以 `bytea` 返回 RESP2 回复。 |
{.wide .expand}

```sql
SELECT encode(redis.command(ARRAY['PING']), 'hex');
-- 2b504f4e470d0a (+PONG\r\n)

SELECT convert_from(redis.command(ARRAY['GET', 'example:key'], 1), 'UTF8');
-- 从逻辑库 1 读取 example:key
```

`redis.command` 内部会调用 `redis.command_bin`，因此调用方角色需要同时具备 `USAGE ON SCHEMA redis`、这两个函数的 `EXECUTE` 权限，以及对应能力标记函数（`redis._read()`、`redis._write()` 或 `redis._admin()`）的 `EXECUTE` 权限。完整授权语句见[认证与权限](/docs/redis/operations/security/#permissions)。

## 错误码、保存点与事务范围 {#errors}

- **共享事务：** 两个函数均直接加入调用方的 `READ COMMITTED` PostgreSQL 事务（拒绝 `REPEATABLE READ` 与 `SERIALIZABLE`）。即便通过 SQL `SELECT` 调用，像 `SET` 这样的写入命令仍会修改表数据并检查 `redis._write()` 权限。
- **SQLSTATE 错误码：** Redis 命令错误（如 `WRONGTYPE` 或参数语法错误）抛出 SQLSTATE `RD001`；被 `CLIENT PAUSE` 拦截的命令抛出 SQLSTATE `RD002`；PostgreSQL 引擎级错误（如死锁或约束冲突）保留原生 PostgreSQL 错误码。
- **保存点恢复：** 未捕获的 `RD001` 会使当前 SQL 事务进入中止状态。若需在事务内从单条 Redis 命令错误中恢复而不丢失前序 SQL 写入，请使用 `SAVEPOINT`（或在 PL/pgSQL 中使用 `BEGIN ... EXCEPTION WHEN SQLSTATE 'RD001' THEN ... END`）。
- **单次调用逻辑库：** `db` 参数仅对当次函数调用生效；在 `redis.command` 内执行 `SELECT` 不会改变后续 SQL 调用的默认逻辑库。

## 阻塞与 Pub/Sub 会话接口 {#sessions}

普通 SQL 函数调用无法在等待其他事务发布消息或推入列表元素时挂起并提交当前事务。如需跨多个 SQL 事务执行阻塞命令（`BLPOP`、`BLMOVE`、`BZPOPMIN`、`XREAD BLOCK`、`XREADGROUP BLOCK`、`WAIT`）或 Pub/Sub 订阅，请使用会话函数：

{.wide}
| 函数签名 | 位置参数 | 返回值（`bytea`） |
| --- | --- | --- |
| `redis.blocking_begin(bytea[], bytea, integer DEFAULT 0)` | `args, token, db=0` | 以 RESP2 回复编码登记阻塞命令；返回 2 元素 RESP2 数组 `[flag, result]`。 |
| `redis.blocking_begin(bytea[], bytea, integer, integer)` | `args, token, db, protocol` | 以指定回复协议（`2` 或 `3`）登记阻塞命令；返回 `[flag, result]`。 |
| `redis.blocking_poll(bytea, integer DEFAULT 0)` | `token, db=0` | 轮询阻塞结果并续期租约；返回 `[flag, result]`。 |
| `redis.blocking_cancel(bytea, integer DEFAULT 0)` | `token, db=0` | 删除阻塞登记并返回 `+OK\r\n`。 |
| `redis.pubsub_open(bytea, integer DEFAULT 2)` | `token, protocol=2` | 以协议 `2` 或 `3` 打开 Pub/Sub 会话；返回 `+OK\r\n`。 |
| `redis.pubsub_change(bytea, bytea[])` | `token, args` | 执行订阅变更命令（`SUBSCRIBE`、`UNSUBSCRIBE`、`PSUBSCRIBE`、`SSUBSCRIBE` 等）；返回 `[count, frames]`。 |
| `redis.pubsub_poll(bytea)` | `token` | 在当前事务内取出排队消息；返回 `[count, frames]`。 |
| `redis.pubsub_cancel(bytea)` | `token` | 关闭 Pub/Sub 会话并清理排队消息；返回 `+OK\r\n`。 |
{.wide .expand}

参数与生命周期规则：

- `token` 是由调用方为每次阻塞等待或每个 Pub/Sub 会话生成的唯一 32 字节 `bytea`。后续的 `poll`、`change` 与 `cancel` 调用必须使用相同的 `LOGIN` 与当前执行角色。
- 阻塞操作返回的 `[flag, result]` 中，`flag = 0`（伴随空 bulk 字符串）表示仍在等待，`flag = 1` 表示结果已就绪。调用方应先执行 `blocking_begin` 并提交事务，再在后续事务中调用 `blocking_poll`；结果固定后重复轮询会返回同一结果，不会再次弹出新元素。
- 在 Pub/Sub 会话中，`pubsub_poll` 会在调用方事务内从 `redis._pubsub_event` 删除已投递的消息行；如果该事务回滚，消息将恢复到队列中。
