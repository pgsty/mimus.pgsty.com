---
title: "连接 Redis 客户端"
description: "用 redis-cli 或驱动完成认证，然后写入并读取一个键。"
weight: 10
icon: fa-solid fa-terminal
---

请先完成[快速上手](/docs/redis/quickstart/)。本教程使用 `redis-cli`、`pgredis_app` 角色与 `pgredis_demo` 数据库，网关监听 `127.0.0.1:6379`（若使用网关默认参数则为 `56379`）。

## 打开 RESP2 会话 {#connect}

使用 `redis-cli` 连接并以 `pgredis_app` 身份认证：

```sh
redis-cli -h 127.0.0.1 -p 6379 --user pgredis_app --askpass
```

输入 PostgreSQL 角色 `pgredis_app` 的密码后，在提示符下依次执行：

```text
> PING
PONG
> SET pgredis:demo:client ready
OK
> GET pgredis:demo:client
"ready"
> SELECT 1
OK
> EXISTS pgredis:demo:client
(integer) 0
> SELECT 0
OK
> DEL pgredis:demo:client
(integer) 1
> QUIT
OK
```

`SELECT 1` 将当前连接切换到逻辑库 `1`。由于 `pgredis:demo:client` 创建在逻辑库 `0`，逻辑库 `1` 中 `EXISTS` 返回 `0`；切回 `SELECT 0` 后即可删除该键。

## 使用 RESP3 {#resp3}

网关在同一监听端口上同时支持 RESP2 与 RESP3。向 `redis-cli` 传入 `-3`（或发送 `HELLO 3`）即可协商使用 RESP3：

```sh
redis-cli -3 -h 127.0.0.1 -p 6379 --user pgredis_app --askpass
```

两个协议版本访问同一组 PostgreSQL 表。

## 处理响应丢失 {#failures}

每条独立命令都会先在 PostgreSQL 中完成提交，随后网关才向客户端连接写出应答。如果网络在 PostgreSQL 提交之后、客户端读到应答之前中断，写入实际已经生效。不要对 `INCR`、`LPUSH` 等非幂等命令盲目自动重试；详见[断连与未知结果](/docs/redis/compatibility/#failure)。
