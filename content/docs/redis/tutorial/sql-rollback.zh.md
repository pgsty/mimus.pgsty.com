---
title: "一起回滚 SQL 与 Redis"
description: "在一个 PostgreSQL 事务里同时写业务行和 Redis 键。"
weight: 20
icon: fa-solid fa-rotate-left
---

使用[快速上手](/docs/redis/quickstart/)中创建的 `pgredis_demo` 数据库与 `pgredis_app` 角色。以应用角色连接 `psql`：

```sh
psql -h 127.0.0.1 -p 5432 -U pgredis_app -d pgredis_demo
```

## 执行并回滚事务 {#transaction}

先创建一张临时业务表，然后在同一个事务中插入业务行并写入 Redis 键，最后执行 `ROLLBACK`：

```sql
CREATE TEMP TABLE pgredis_demo_row(id integer PRIMARY KEY, state text);
BEGIN;
INSERT INTO pgredis_demo_row VALUES (42, 'ready');
SELECT redis.command(ARRAY['SET', 'pgredis:demo:42', 'ready']);
SELECT redis.command(ARRAY['GET', 'pgredis:demo:42']);
ROLLBACK;

SELECT count(*) FROM pgredis_demo_row;
SELECT convert_from(redis.command(ARRAY['EXISTS', 'pgredis:demo:42']), 'UTF8');
```

`ROLLBACK` 之后，`SELECT count(*) FROM pgredis_demo_row;` 返回 `0`，`EXISTS` 解码后的回复为 `:0\r\n`（表示键不存在）。临时表在 `BEGIN` 之前创建因此保留，而事务内的 SQL 插入与 Redis `SET` 一起被回滚。

## 工作原理 {#result}

`redis.command` 与 `redis.command_bin` 直接加入调用方的 PostgreSQL 事务（仅支持 `READ COMMITTED` 隔离级别），操作扩展底层受 WAL 保护的表。外部 RESP 连接上的请求各自运行在独立事务中，不会自动加入这个 SQL 事务。

练习结束后清理临时表：

```sql
DROP TABLE pgredis_demo_row;
```

接下来可参阅[事务性发件箱](/docs/redis/tutorial/outbox/)，在同一事务内提交业务行与 Redis Stream 事件。
