---
title: "数据类型"
description: "字符串、哈希、列表、集合、有序集合、Stream、位图、HyperLogLog 与地理位置。"
weight: 20
icon: fa-solid fa-shapes
---

`pgredis` 在 PostgreSQL 18 表中实现了 Redis 7.2.4 核心数据类型及派生结构的命令族。每个键在 `redis._keyspace` 中占有一行元数据记录，并将实际载荷保存在对应的类型子表中。底层表结构见[存储布局](/docs/redis/architecture/storage/)，完整命令列表见[命令清单](/docs/redis/reference/commands/)。

## 核心类型 {#core}

{.wide}
| 类型 | 底层存储表 | 主要用途 | 代表命令 |
| --- | --- | --- | --- |
| String（字符串） | `redis._string` | 字节序列、整数、浮点数或位图 | `SET`、`GET`、`MSET`、`MGET`、`INCR`、`INCRBYFLOAT`、`LCS` |
| Hash（哈希） | `redis._hash` | 单键下的字段—值映射 | `HSET`、`HGET`、`HMGET`、`HGETALL`、`HINCRBY`、`HRANDFIELD`、`HSCAN` |
| List（列表） | `redis._list`、`redis._list_length` | 允许重复的有序元素序列 | `LPUSH`、`RPUSH`、`LPOP`、`LRANGE`、`LINDEX`、`LINSERT`、`BLMOVE`、`BLPOP` |
| Set（集合） | `redis._set` | 不重复成员的无序集合 | `SADD`、`SREM`、`SMEMBERS`、`SISMEMBER`、`SUNION`、`SINTER`、`SSCAN` |
| Sorted set（有序集合） | `redis._zset` | 先按 `float8` 分数、再按成员原始字节排序的唯一成员集合 | `ZADD`、`ZRANGE`、`ZREM`、`ZSCORE`、`ZRANK`、`ZUNIONSTORE`、`BZPOPMIN` |
| Stream | `redis._stream`、`redis._stream_group`、`redis._stream_pel` | 按 `(ms, seq)` ID 排序并支持消费者组的追加日志 | `XADD`、`XRANGE`、`XREAD`、`XGROUP`、`XREADGROUP`、`XACK`、`XAUTOCLAIM` |
{.wide .expand}

键名、字符串值、哈希字段、列表元素、集合成员与有序集合成员均以 `bytea` 存储，完整保留包含 `NUL`（`\x00`）字节在内的任意二进制序列。在 SQL 中读写非 UTF-8 或含 `NUL` 字节的数据时，请使用 [`redis.command_bin`](/docs/redis/tutorial/binary-data/)。

## 位图、GEO 与 HyperLogLog {#derived}

- **位图（Bitmap）：** `SETBIT`、`GETBIT`、`BITCOUNT`、`BITPOS`、`BITOP` 以及 `BITFIELD` / `BITFIELD_RO` 直接操作 `redis._string` 中的底层字符串字节，与 `GET` 和 `SET` 保持逐字节兼容。
- **地理位置（GEO）：** `GEOADD`、`GEODIST`、`GEOHASH`、`GEOPOS`、`GEORADIUS`、`GEORADIUSBYMEMBER`、`GEOSEARCH` 与 `GEOSEARCHSTORE` 将 52 位 geohash 整数作为分数存入 `redis._zset`。支持按半径与矩形范围查询、结果数量限制、`ASC`/`DESC` 排序以及写入目标键；若手工向同一有序集合写入超出有效 GEO 域的分数，边界报错行为与 Redis 存在差异。
- **HyperLogLog：** `PFADD`、`PFCOUNT` 与 `PFMERGE` 在字符串值内部存储 Redis 7.2.4 的稀疏与稠密 HLL 表示（`HYLL` 头部），因此 `GET` 与 `SET` 可直接读取或恢复原始 HyperLogLog 状态。

## 对象操作 {#objects}

- **`DUMP` 与 `RESTORE`：** `DUMP` 按带 64 位 CRC64 校验和的 Redis RDB v11 载荷格式导出单个键，`RESTORE` 则根据载荷重建键（支持 `REPLACE`、`ABSTTL`、`IDLETIME`、`FREQ`）。它们仅针对单个键工作，不导出或恢复整库 `.rdb` 或 AOF 文件；整库备份请使用 PostgreSQL 工具（见[升级与恢复](/docs/redis/operations/upgrade/#backup)）。
- **`OBJECT` 与 `DEBUG OBJECT`：** `OBJECT ENCODING` 返回兼容 Redis 的编码名称（`int`、`embstr`、`raw`、`listpack`、`hashtable`、`skiplist`、`stream`）。`OBJECT IDLETIME` 与 `OBJECT FREQ` 需要启用 `pg_redis.object_heat_tracking = on`，而精确的 listpack/quicklist 转换跟踪需要启用 `pg_redis.list_layout_tracking = on`（两者默认均为 `off`，以避免常规读取和列表写入产生额外的元数据更新；详见[兼容性](/docs/redis/compatibility/#object-metadata)）。
