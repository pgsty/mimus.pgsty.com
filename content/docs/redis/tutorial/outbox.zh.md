---
title: "事务性发件箱"
description: "把业务行与 Stream 事件一起提交，然后消费并确认。"
weight: 40
icon: fa-solid fa-paper-plane
---

本教程基于 pgredis 源码仓库中的 `examples/outbox.sql`（Apache-2.0）构建事务性发件箱（Transactional Outbox）。生产者在同一个 PostgreSQL 事务中写入订单行并通过 `XADD` 追加 Redis Stream 事件；消费者通过 RESP 从 Stream 消费者组读取事件，再在同一个 PostgreSQL 事务中写入发货结果并执行 `XACK`。

> [!NOTE]
> 在提交 `715827aa0`（Linux arm64，PostgreSQL 18.6，2026-10-21）上，`examples/outbox.sql` 集成套件在 4 种认证与协议组合（`native` 与 `redis-acl` × `RESP2` 与 `RESP3`）下各通过 `46/46` 项检查，覆盖事务回滚、保存点、二进制载荷、并发去重、消费者接管以及 `COMMIT` 回复丢失后的幂等恢复。

## 1. 安装发件箱表结构与消费者组 {#prepare}

使用[快速上手](/docs/redis/quickstart/)中的 `pgredis_demo` 数据库与 `pgredis_app` 角色。确认逻辑库 `0` 中尚不存在键 `pgredis:outbox:orders`，且数据库中尚无 `pgredis_outbox_demo` schema。

以超级用户（`postgres`）身份执行 `examples/outbox.sql`：

```sh
psql -X -h 127.0.0.1 -p 5432 -U postgres -d pgredis_demo \
  -v ON_ERROR_STOP=1 -f examples/outbox.sql
```

脚本会创建三张表（`orders`、`events`、`shipments`）、两个 `SECURITY INVOKER` 函数（`place_order`、`apply_order`），以及 `pgredis:outbox:orders` 上的消费者组 `shipping`：

```sql
CREATE SCHEMA pgredis_outbox_demo;

CREATE TABLE pgredis_outbox_demo.orders (
    request_id uuid PRIMARY KEY,
    payload bytea NOT NULL
);

CREATE TABLE pgredis_outbox_demo.events (
    request_id uuid PRIMARY KEY REFERENCES pgredis_outbox_demo.orders,
    event_id text NOT NULL UNIQUE
);

CREATE TABLE pgredis_outbox_demo.shipments (
    request_id uuid PRIMARY KEY REFERENCES pgredis_outbox_demo.orders,
    payload bytea NOT NULL
);
```

向应用角色 `pgredis_app` 授予发件箱 schema 的访问权限：

```sql
GRANT USAGE ON SCHEMA pgredis_outbox_demo TO pgredis_app;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA pgredis_outbox_demo TO pgredis_app;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA pgredis_outbox_demo TO pgredis_app;
```

## 2. 在同一事务中创建订单并发布 Stream 事件 {#produce}

以 `pgredis_app` 连接 `psql`：

```sh
psql -X -h 127.0.0.1 -p 5432 -U pgredis_app -d pgredis_demo \
  -v ON_ERROR_STOP=1
```

为业务操作分配稳定的 `request_id` UUID，在 `READ COMMITTED` 事务中调用 `place_order`：

```sql
\set request_id '00000000-0000-0000-0000-000000000001'
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT pgredis_outbox_demo.place_order(
  :'request_id'::uuid,
  convert_to('{"item":"book","quantity":1}', 'UTF8')
) AS event_id \gset
COMMIT;
\echo :event_id
```

`place_order` 先写入 `orders` 表，再调用 `redis.command(ARRAY['XADD', 'pgredis:outbox:orders', '*', 'request_id', p_request::text])`，并将返回的 Stream 条目 ID 存入 `events` 表：

- 用相同的 `request_id` 和完全相同的 `payload` 字节再次调用 `place_order`，会直接返回原 `event_id`，不会重复写入 Stream 条目。
- 并发重复调用会在 `orders` 主键上等待前一个事务结束。
- 同一 `request_id` 传入不同载荷字节会抛出 SQLSTATE `22023`。
- 若 SQL 事务执行 `ROLLBACK`，`orders` 行、`events` 映射与 Stream 条目会一起撤销。

## 3. 消费并确认事件 {#consume}

在另一个终端用 `redis-cli` 连接网关，从消费者组 `shipping` 读取下一条待处理事件：

```sh
redis-cli -h 127.0.0.1 -p 6379 --user pgredis_app --askpass
```

```text
> SELECT 0
OK
> XREADGROUP GROUP shipping worker-1 COUNT 1 BLOCK 5000 STREAMS pgredis:outbox:orders >
```

记录返回的 Stream 条目 ID（例如 `1761955200000-0`）与 `request_id` 字段。先完成这次 `XREADGROUP` 请求，再开启消费端的 SQL 事务。在确认之前，该条目一直保留在消费者组的待确认列表（PEL）中。

在 `psql` 会话中，于同一个 SQL 事务内写入发货结果并执行 `XACK`：

```sql
\set request_id '00000000-0000-0000-0000-000000000001'
\prompt 'Stream entry ID: ' event_id
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT pgredis_outbox_demo.apply_order(:'request_id'::uuid, :'event_id');
COMMIT;
```

`apply_order` 核对 `event_id` 与 `events` 表一致后，将订单载荷写入 `shipments`（`ON CONFLICT DO NOTHING`），并在同一事务内调用 `XACK`：

- 首次执行时，`apply_order` 返回 `true`，并要求 `XACK` 必须确认 `1` 条待确认记录（若 `XACK` 返回 `:0`，函数会抛出异常并回滚 `shipments`）。
- 首次事务提交后再次或并发调用 `apply_order`，函数会返回 `false`，不会插入重复发货行。

查询已提交的发货记录：

```sql
SELECT request_id, convert_from(payload, 'UTF8')
FROM pgredis_outbox_demo.shipments;
```

## 4. 消费者中断或提交回复丢失后的恢复 {#recovery}

- **消费者在 `COMMIT` 前退出：** 若 `worker-1` 在提交前中断，可执行 `XREADGROUP GROUP shipping worker-1 COUNT 10 STREAMS pgredis:outbox:orders 0` 读取该消费者自己的待确认条目，或由其他消费者在空闲超时后通过 `XAUTOCLAIM` / `XCLAIM` 接管，再用返回的 `request_id` 与 `event_id` 调用 `apply_order`。请保持 `XREADGROUP` 与 `XAUTOCLAIM` 在 SQL 事务之外执行，且不要在 `apply_order` 之前单独发送 `XACK`。
- **`COMMIT` 回复丢失：** 若提交期间网络断开导致结果未知，应用可在新连接上用相同的参数再次调用 `place_order(request_id, payload)` 或 `apply_order(request_id, event_id)`。主键约束会等待未结束的原事务，并按已持久化状态消除重复。
