---
title: "二进制键与值"
description: "通过 RESP 与 redis.command_bin 按字节原样存取键和值。"
weight: 30
icon: fa-solid fa-file-code
---

PostgreSQL 的 `text` 类型不允许包含 `NUL`（`\x00`）字节或非法 UTF-8 序列，而 Redis 的键和值可以是任意字节序列。从 SQL 调用时使用 `redis.command_bin(bytea[], integer)`（或通过 RESP 直接发送二进制帧），即可在不经过文本编码转换的情况下原样存取任意字节。

## 发送与读取原始字节 {#bytes}

以 `pgredis_app` 连接 `pgredis_demo`（`psql -h 127.0.0.1 -p 5432 -U pgredis_app -d pgredis_demo`），传入包含 `\x00` 与 `\xff` 的 `bytea[]` 参数：

```sql
BEGIN;
SELECT redis.command_bin(ARRAY[
  'SET'::bytea, decode('006bff', 'hex'), decode('00ff', 'hex')
]);
SELECT encode(redis.command_bin(ARRAY[
  'GET'::bytea, decode('006bff', 'hex')
]), 'hex');
ROLLBACK;
```

`GET` 查询返回十六进制字符串 `24320d0a00ff0d0a`：

- `24320d0a` 是 RESP bulk 字符串头 `$2\r\n`（长度 2 字节）。
- `00ff` 是原样返回的 2 字节载荷。
- `0d0a` 是结尾的 `\r\n`。

## 保持二进制接口 {#interface}

只要键、值、Hash 字段、Set 成员、ZSet 成员或 Pub/Sub 频道名可能包含 `NUL` 字节或非 UTF-8 字节，就应使用 `redis.command_bin(bytea[], integer)`。按 `bytea` 解析外层 RESP 帧后再读取载荷字节，不要将任意二进制载荷转成 PostgreSQL `text` 或 JSON 字符串。
