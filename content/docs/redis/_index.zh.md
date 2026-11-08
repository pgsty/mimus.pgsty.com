---
title: Redis
description: "通过 pgredis 网关提供 Redis 命令，数据保存在 PostgreSQL 表中。"
weight: 60
icon: fa-solid fa-bolt
sidebar_root_for: self
menus:
  main:
    identifier: docs-redis
    parent: docs
    weight: 60
    params:
      icon: fa-solid fa-bolt
cascade:
  theme_color: '#b42318'
  theme_color_dark: '#f28b82'
---

Redis 客户端把 Redis 7.2.4 单机命令发给 **pgredis** 网关，网关在 `pg_redis` 扩展里执行每条命令，所有键都保存在
普通的 PostgreSQL 表中。同样的命令也能从 SQL 调用，所以一次 Redis 写入可以和业务数据一起提交或回滚。

| 项目 | 说明 |
| --- | --- |
| 状态 | **候选版本。**pgredis 0.1.0；候选版本 `v0.1.0-rc1`（2026-11-08）：本地 tag 位于 `2f8ee8d6a`，安装包来自 `11411411d`，未发布。扩展 schema 0.54，ABI 3。 |
| 端口 | Mimus 规划为 6379；网关默认 `127.0.0.1:56379` |
| 网关 | `pgredis`，Go：RESP2/RESP3、TLS、认证、会话、`MULTI` 队列、连接池 |
| 扩展 | `pg_redis`，C，schema `redis`；需要超级用户权限和 `shared_preload_libraries`（后台过期进程） |
| 内核补丁 | 不需要；可在原生 PostgreSQL 18 上运行 |
| 许可证 | Apache-2.0；派生自 Redis 7.2.4 的代码保留其 BSD-3-Clause 声明 |
{.fields}

## Redis 如何映射到 PostgreSQL {#mapping}

- **数据类型**都是写 WAL 的表：`redis._keyspace` 保存二进制键、类型、值和过期时间；
  `_hash`、`_list`、`_set`、`_zset` 和 `_stream*` 系列表保存其余内容。
- **每条命令是一个 PostgreSQL 事务。**提交之后才返回应答。`EXEC` 把整个队列放进一个事务执行。
  结果未知的应答绝不重放。
- **SQL**：`redis.command(text[], db)` 与 `redis.command_bin(bytea[], db)` 调用同一个核心，加入调用方的事务
  （只支持 `READ COMMITTED`）。
- **Pub/Sub 与阻塞命令**用表加 `NOTIFY` 唤醒和租约实现。
- **写命令**中，除普通 `GET`/`SET` 外，同一个库内逐条执行，吞吐受 WAL 刷盘延迟限制。

## 试一试 {#try}

```sql
CREATE TEMP TABLE demo_row(id integer PRIMARY KEY, state text);
BEGIN;
INSERT INTO demo_row VALUES (42, 'ready');
SELECT redis.command(ARRAY['SET', 'demo:42', 'ready']);
ROLLBACK;  -- 这一行和这个 Redis 键一起消失
SELECT convert_from(redis.command(ARRAY['EXISTS', 'demo:42']), 'UTF8');  -- :0
```

## 不在范围内 {#out-of-scope}

Lua 脚本、Functions、Cluster、Sentinel、Redis 复制、AOF/RDB 文件、`maxmemory` 淘汰和模块。Redis ACL 模式是 Beta，
尚不完整。扩展需要超级用户和预加载，因此装不进托管 PostgreSQL 服务。

## 来源与署名 {#source}

pgredis 由 PGSTY 与 pgredis 贡献者开发。Redis 是 Redis Ltd. 的商标；Mimus 与 Redis Ltd. 无关联。

本栏目的页面改编自 pgredis 配套文档，© PGSTY 与 pgredis 贡献者，CC BY 4.0；见[许可与署名](/about/license/#adapted)。
