---
title: "命令清单"
description: "Redis 7.2.4 命令清单及各命令族的实现状态。"
weight: 10
icon: fa-solid fa-list
---

本页直接由 `pgredis` 仓库的 `spec/commands.json`（`v0.1.0-rc1`，schema `0.54`，提交 `11411411d72ab45456904cc602cefbb13b68ff25`）生成，共收录 392 个 Redis 7.2.4 命令与子命令条目：

- **305 个条目**标记为 `partial-slice`（已在 C 扩展、Go 网关或两者中实现）。
- **87 个条目**标记为 `pending`（含 Cluster 32 项、Sentinel 22 项、Scripting 19 项与 Server 14 项，调用时返回显式不支持错误）。
- 规范文件中全部 392 个条目的 `compatibility_verified` 均为 `false`：`partial-slice` 仅标识代码实现已存在，不等同于完整兼容认证。带日期绑定的测试结果见[兼容性](/docs/redis/compatibility/)与[状态](/docs/redis/status/)。

在参数数量（Arity）列中，正整数表示包含命令词在内的精确参数个数，负整数表示最少参数个数（例如 `SET` 的 `-3` 表示至少需要命令词、键名和值三个参数）。

## 按命令族汇总 {#summary}

{.wide}
| 命令族 | 总数 | `partial-slice` | `pending` | 执行位置 |
| --- | ---: | ---: | ---: | --- |
| [字符串](#string) | 22 | 22 | 0 | `extension` |
| [哈希](#hash) | 16 | 16 | 0 | `extension` |
| [列表](#list) | 22 | 22 | 0 | `extension` |
| [集合](#set) | 17 | 17 | 0 | `extension` |
| [有序集合](#sorted-set) | 35 | 35 | 0 | `extension` |
| [Stream](#stream) | 25 | 25 | 0 | `extension` |
| [位图](#bitmap) | 7 | 7 | 0 | `extension` |
| [地理位置（GEO）](#geo) | 10 | 10 | 0 | `extension` |
| [HyperLogLog](#hyperloglog) | 5 | 5 | 0 | `extension` |
| [键空间](#generic) | 34 | 34 | 0 | `extension` |
| [事务](#transactions) | 5 | 5 | 0 | `gateway+extension` |
| [发布订阅（Pub/Sub）](#pubsub) | 15 | 15 | 0 | `extension` |
| [连接](#connection) | 26 | 26 | 0 | `extension`, `gateway`, `gateway+extension` |
| [服务器](#server) | 76 | 62 | 14 | `extension` |
| [集群（Cluster）](#cluster) | 32 | 0 | 32 | `extension` |
| [哨兵（Sentinel）](#sentinel) | 22 | 0 | 22 | `extension` |
| [脚本（Scripting）](#scripting) | 23 | 4 | 19 | `extension` |
{.wide .expand}

## 字符串 {#string}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `APPEND` | 3 | `extension` | `partial-slice（已实现切片）` |
| `DECR` | 2 | `extension` | `partial-slice（已实现切片）` |
| `DECRBY` | 3 | `extension` | `partial-slice（已实现切片）` |
| `GET` | 2 | `extension` | `partial-slice（已实现切片）` |
| `GETDEL` | 2 | `extension` | `partial-slice（已实现切片）` |
| `GETEX` | -2 | `extension` | `partial-slice（已实现切片）` |
| `GETRANGE` | 4 | `extension` | `partial-slice（已实现切片）` |
| `GETSET` | 3 | `extension` | `partial-slice（已实现切片）` |
| `INCR` | 2 | `extension` | `partial-slice（已实现切片）` |
| `INCRBY` | 3 | `extension` | `partial-slice（已实现切片）` |
| `INCRBYFLOAT` | 3 | `extension` | `partial-slice（已实现切片）` |
| `LCS` | -3 | `extension` | `partial-slice（已实现切片）` |
| `MGET` | -2 | `extension` | `partial-slice（已实现切片）` |
| `MSET` | -3 | `extension` | `partial-slice（已实现切片）` |
| `MSETNX` | -3 | `extension` | `partial-slice（已实现切片）` |
| `PSETEX` | 4 | `extension` | `partial-slice（已实现切片）` |
| `SET` | -3 | `extension` | `partial-slice（已实现切片）` |
| `SETEX` | 4 | `extension` | `partial-slice（已实现切片）` |
| `SETNX` | 3 | `extension` | `partial-slice（已实现切片）` |
| `SETRANGE` | 4 | `extension` | `partial-slice（已实现切片）` |
| `STRLEN` | 2 | `extension` | `partial-slice（已实现切片）` |
| `SUBSTR` | 4 | `extension` | `partial-slice（已实现切片）` |

## 哈希 {#hash}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `HDEL` | -3 | `extension` | `partial-slice（已实现切片）` |
| `HEXISTS` | 3 | `extension` | `partial-slice（已实现切片）` |
| `HGET` | 3 | `extension` | `partial-slice（已实现切片）` |
| `HGETALL` | 2 | `extension` | `partial-slice（已实现切片）` |
| `HINCRBY` | 4 | `extension` | `partial-slice（已实现切片）` |
| `HINCRBYFLOAT` | 4 | `extension` | `partial-slice（已实现切片）` |
| `HKEYS` | 2 | `extension` | `partial-slice（已实现切片）` |
| `HLEN` | 2 | `extension` | `partial-slice（已实现切片）` |
| `HMGET` | -3 | `extension` | `partial-slice（已实现切片）` |
| `HMSET` | -4 | `extension` | `partial-slice（已实现切片）` |
| `HRANDFIELD` | -2 | `extension` | `partial-slice（已实现切片）` |
| `HSCAN` | -3 | `extension` | `partial-slice（已实现切片）` |
| `HSET` | -4 | `extension` | `partial-slice（已实现切片）` |
| `HSETNX` | 4 | `extension` | `partial-slice（已实现切片）` |
| `HSTRLEN` | 3 | `extension` | `partial-slice（已实现切片）` |
| `HVALS` | 2 | `extension` | `partial-slice（已实现切片）` |

## 列表 {#list}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `BLMOVE` | 6 | `extension` | `partial-slice（已实现切片）` |
| `BLMPOP` | -5 | `extension` | `partial-slice（已实现切片）` |
| `BLPOP` | -3 | `extension` | `partial-slice（已实现切片）` |
| `BRPOP` | -3 | `extension` | `partial-slice（已实现切片）` |
| `BRPOPLPUSH` | 4 | `extension` | `partial-slice（已实现切片）` |
| `LINDEX` | 3 | `extension` | `partial-slice（已实现切片）` |
| `LINSERT` | 5 | `extension` | `partial-slice（已实现切片）` |
| `LLEN` | 2 | `extension` | `partial-slice（已实现切片）` |
| `LMOVE` | 5 | `extension` | `partial-slice（已实现切片）` |
| `LMPOP` | -4 | `extension` | `partial-slice（已实现切片）` |
| `LPOP` | -2 | `extension` | `partial-slice（已实现切片）` |
| `LPOS` | -3 | `extension` | `partial-slice（已实现切片）` |
| `LPUSH` | -3 | `extension` | `partial-slice（已实现切片）` |
| `LPUSHX` | -3 | `extension` | `partial-slice（已实现切片）` |
| `LRANGE` | 4 | `extension` | `partial-slice（已实现切片）` |
| `LREM` | 4 | `extension` | `partial-slice（已实现切片）` |
| `LSET` | 4 | `extension` | `partial-slice（已实现切片）` |
| `LTRIM` | 4 | `extension` | `partial-slice（已实现切片）` |
| `RPOP` | -2 | `extension` | `partial-slice（已实现切片）` |
| `RPOPLPUSH` | 3 | `extension` | `partial-slice（已实现切片）` |
| `RPUSH` | -3 | `extension` | `partial-slice（已实现切片）` |
| `RPUSHX` | -3 | `extension` | `partial-slice（已实现切片）` |

## 集合 {#set}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `SADD` | -3 | `extension` | `partial-slice（已实现切片）` |
| `SCARD` | 2 | `extension` | `partial-slice（已实现切片）` |
| `SDIFF` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SDIFFSTORE` | -3 | `extension` | `partial-slice（已实现切片）` |
| `SINTER` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SINTERCARD` | -3 | `extension` | `partial-slice（已实现切片）` |
| `SINTERSTORE` | -3 | `extension` | `partial-slice（已实现切片）` |
| `SISMEMBER` | 3 | `extension` | `partial-slice（已实现切片）` |
| `SMEMBERS` | 2 | `extension` | `partial-slice（已实现切片）` |
| `SMISMEMBER` | -3 | `extension` | `partial-slice（已实现切片）` |
| `SMOVE` | 4 | `extension` | `partial-slice（已实现切片）` |
| `SPOP` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SRANDMEMBER` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SREM` | -3 | `extension` | `partial-slice（已实现切片）` |
| `SSCAN` | -3 | `extension` | `partial-slice（已实现切片）` |
| `SUNION` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SUNIONSTORE` | -3 | `extension` | `partial-slice（已实现切片）` |

## 有序集合 {#sorted-set}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `BZMPOP` | -5 | `extension` | `partial-slice（已实现切片）` |
| `BZPOPMAX` | -3 | `extension` | `partial-slice（已实现切片）` |
| `BZPOPMIN` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ZADD` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ZCARD` | 2 | `extension` | `partial-slice（已实现切片）` |
| `ZCOUNT` | 4 | `extension` | `partial-slice（已实现切片）` |
| `ZDIFF` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ZDIFFSTORE` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ZINCRBY` | 4 | `extension` | `partial-slice（已实现切片）` |
| `ZINTER` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ZINTERCARD` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ZINTERSTORE` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ZLEXCOUNT` | 4 | `extension` | `partial-slice（已实现切片）` |
| `ZMPOP` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ZMSCORE` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ZPOPMAX` | -2 | `extension` | `partial-slice（已实现切片）` |
| `ZPOPMIN` | -2 | `extension` | `partial-slice（已实现切片）` |
| `ZRANDMEMBER` | -2 | `extension` | `partial-slice（已实现切片）` |
| `ZRANGE` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ZRANGEBYLEX` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ZRANGEBYSCORE` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ZRANGESTORE` | -5 | `extension` | `partial-slice（已实现切片）` |
| `ZRANK` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ZREM` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ZREMRANGEBYLEX` | 4 | `extension` | `partial-slice（已实现切片）` |
| `ZREMRANGEBYRANK` | 4 | `extension` | `partial-slice（已实现切片）` |
| `ZREMRANGEBYSCORE` | 4 | `extension` | `partial-slice（已实现切片）` |
| `ZREVRANGE` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ZREVRANGEBYLEX` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ZREVRANGEBYSCORE` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ZREVRANK` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ZSCAN` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ZSCORE` | 3 | `extension` | `partial-slice（已实现切片）` |
| `ZUNION` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ZUNIONSTORE` | -4 | `extension` | `partial-slice（已实现切片）` |

## Stream {#stream}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `XACK` | -4 | `extension` | `partial-slice（已实现切片）` |
| `XADD` | -5 | `extension` | `partial-slice（已实现切片）` |
| `XAUTOCLAIM` | -6 | `extension` | `partial-slice（已实现切片）` |
| `XCLAIM` | -6 | `extension` | `partial-slice（已实现切片）` |
| `XDEL` | -3 | `extension` | `partial-slice（已实现切片）` |
| `XGROUP` | -2 | `extension` | `partial-slice（已实现切片）` |
| `XGROUP CREATE` | -5 | `extension` | `partial-slice（已实现切片）` |
| `XGROUP CREATECONSUMER` | 5 | `extension` | `partial-slice（已实现切片）` |
| `XGROUP DELCONSUMER` | 5 | `extension` | `partial-slice（已实现切片）` |
| `XGROUP DESTROY` | 4 | `extension` | `partial-slice（已实现切片）` |
| `XGROUP HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `XGROUP SETID` | -5 | `extension` | `partial-slice（已实现切片）` |
| `XINFO` | -2 | `extension` | `partial-slice（已实现切片）` |
| `XINFO CONSUMERS` | 4 | `extension` | `partial-slice（已实现切片）` |
| `XINFO GROUPS` | 3 | `extension` | `partial-slice（已实现切片）` |
| `XINFO HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `XINFO STREAM` | -3 | `extension` | `partial-slice（已实现切片）` |
| `XLEN` | 2 | `extension` | `partial-slice（已实现切片）` |
| `XPENDING` | -3 | `extension` | `partial-slice（已实现切片）` |
| `XRANGE` | -4 | `extension` | `partial-slice（已实现切片）` |
| `XREAD` | -4 | `extension` | `partial-slice（已实现切片）` |
| `XREADGROUP` | -7 | `extension` | `partial-slice（已实现切片）` |
| `XREVRANGE` | -4 | `extension` | `partial-slice（已实现切片）` |
| `XSETID` | -3 | `extension` | `partial-slice（已实现切片）` |
| `XTRIM` | -4 | `extension` | `partial-slice（已实现切片）` |

## 位图 {#bitmap}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `BITCOUNT` | -2 | `extension` | `partial-slice（已实现切片）` |
| `BITFIELD` | -2 | `extension` | `partial-slice（已实现切片）` |
| `BITFIELD_RO` | -2 | `extension` | `partial-slice（已实现切片）` |
| `BITOP` | -4 | `extension` | `partial-slice（已实现切片）` |
| `BITPOS` | -3 | `extension` | `partial-slice（已实现切片）` |
| `GETBIT` | 3 | `extension` | `partial-slice（已实现切片）` |
| `SETBIT` | 4 | `extension` | `partial-slice（已实现切片）` |

## 地理位置（GEO） {#geo}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `GEOADD` | -5 | `extension` | `partial-slice（已实现切片）` |
| `GEODIST` | -4 | `extension` | `partial-slice（已实现切片）` |
| `GEOHASH` | -2 | `extension` | `partial-slice（已实现切片）` |
| `GEOPOS` | -2 | `extension` | `partial-slice（已实现切片）` |
| `GEORADIUS` | -6 | `extension` | `partial-slice（已实现切片）` |
| `GEORADIUSBYMEMBER` | -5 | `extension` | `partial-slice（已实现切片）` |
| `GEORADIUSBYMEMBER_RO` | -5 | `extension` | `partial-slice（已实现切片）` |
| `GEORADIUS_RO` | -6 | `extension` | `partial-slice（已实现切片）` |
| `GEOSEARCH` | -7 | `extension` | `partial-slice（已实现切片）` |
| `GEOSEARCHSTORE` | -8 | `extension` | `partial-slice（已实现切片）` |

## HyperLogLog {#hyperloglog}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `PFADD` | -2 | `extension` | `partial-slice（已实现切片）` |
| `PFCOUNT` | -2 | `extension` | `partial-slice（已实现切片）` |
| `PFDEBUG` | 3 | `extension` | `partial-slice（已实现切片）` |
| `PFMERGE` | -2 | `extension` | `partial-slice（已实现切片）` |
| `PFSELFTEST` | 1 | `extension` | `partial-slice（已实现切片）` |

## 键空间 {#generic}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `COPY` | -3 | `extension` | `partial-slice（已实现切片）` |
| `DEL` | -2 | `extension` | `partial-slice（已实现切片）` |
| `DUMP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `EXISTS` | -2 | `extension` | `partial-slice（已实现切片）` |
| `EXPIRE` | -3 | `extension` | `partial-slice（已实现切片）` |
| `EXPIREAT` | -3 | `extension` | `partial-slice（已实现切片）` |
| `EXPIRETIME` | 2 | `extension` | `partial-slice（已实现切片）` |
| `KEYS` | 2 | `extension` | `partial-slice（已实现切片）` |
| `MIGRATE` | -6 | `extension` | `partial-slice（已实现切片）` |
| `MOVE` | 3 | `extension` | `partial-slice（已实现切片）` |
| `OBJECT` | -2 | `extension` | `partial-slice（已实现切片）` |
| `OBJECT ENCODING` | 3 | `extension` | `partial-slice（已实现切片）` |
| `OBJECT FREQ` | 3 | `extension` | `partial-slice（已实现切片）` |
| `OBJECT HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `OBJECT IDLETIME` | 3 | `extension` | `partial-slice（已实现切片）` |
| `OBJECT REFCOUNT` | 3 | `extension` | `partial-slice（已实现切片）` |
| `PERSIST` | 2 | `extension` | `partial-slice（已实现切片）` |
| `PEXPIRE` | -3 | `extension` | `partial-slice（已实现切片）` |
| `PEXPIREAT` | -3 | `extension` | `partial-slice（已实现切片）` |
| `PEXPIRETIME` | 2 | `extension` | `partial-slice（已实现切片）` |
| `PTTL` | 2 | `extension` | `partial-slice（已实现切片）` |
| `RANDOMKEY` | 1 | `extension` | `partial-slice（已实现切片）` |
| `RENAME` | 3 | `extension` | `partial-slice（已实现切片）` |
| `RENAMENX` | 3 | `extension` | `partial-slice（已实现切片）` |
| `RESTORE` | -4 | `extension` | `partial-slice（已实现切片）` |
| `SCAN` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SORT` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SORT_RO` | -2 | `extension` | `partial-slice（已实现切片）` |
| `TOUCH` | -2 | `extension` | `partial-slice（已实现切片）` |
| `TTL` | 2 | `extension` | `partial-slice（已实现切片）` |
| `TYPE` | 2 | `extension` | `partial-slice（已实现切片）` |
| `UNLINK` | -2 | `extension` | `partial-slice（已实现切片）` |
| `WAIT` | 3 | `extension` | `partial-slice（已实现切片）` |
| `WAITAOF` | 4 | `extension` | `partial-slice（已实现切片）` |

## 事务 {#transactions}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `DISCARD` | 1 | `gateway+extension` | `partial-slice（已实现切片）` |
| `EXEC` | 1 | `gateway+extension` | `partial-slice（已实现切片）` |
| `MULTI` | 1 | `gateway+extension` | `partial-slice（已实现切片）` |
| `UNWATCH` | 1 | `gateway+extension` | `partial-slice（已实现切片）` |
| `WATCH` | -2 | `gateway+extension` | `partial-slice（已实现切片）` |

## 发布订阅（Pub/Sub） {#pubsub}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `PSUBSCRIBE` | -2 | `extension` | `partial-slice（已实现切片）` |
| `PUBLISH` | 3 | `extension` | `partial-slice（已实现切片）` |
| `PUBSUB` | -2 | `extension` | `partial-slice（已实现切片）` |
| `PUBSUB CHANNELS` | -2 | `extension` | `partial-slice（已实现切片）` |
| `PUBSUB HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `PUBSUB NUMPAT` | 2 | `extension` | `partial-slice（已实现切片）` |
| `PUBSUB NUMSUB` | -2 | `extension` | `partial-slice（已实现切片）` |
| `PUBSUB SHARDCHANNELS` | -2 | `extension` | `partial-slice（已实现切片）` |
| `PUBSUB SHARDNUMSUB` | -2 | `extension` | `partial-slice（已实现切片）` |
| `PUNSUBSCRIBE` | -1 | `extension` | `partial-slice（已实现切片）` |
| `SPUBLISH` | 3 | `extension` | `partial-slice（已实现切片）` |
| `SSUBSCRIBE` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SUBSCRIBE` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SUNSUBSCRIBE` | -1 | `extension` | `partial-slice（已实现切片）` |
| `UNSUBSCRIBE` | -1 | `extension` | `partial-slice（已实现切片）` |

## 连接 {#connection}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `AUTH` | -2 | `gateway` | `partial-slice（已实现切片）` |
| `CLIENT` | -2 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT CACHING` | 3 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT GETNAME` | 2 | `gateway` | `partial-slice（已实现切片）` |
| `CLIENT GETREDIR` | 2 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT ID` | 2 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT INFO` | 2 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT KILL` | -3 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT LIST` | -2 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT NO-EVICT` | 3 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT NO-TOUCH` | 3 | `gateway+extension` | `partial-slice（已实现切片）` |
| `CLIENT PAUSE` | -3 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT REPLY` | 3 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT SETINFO` | 4 | `gateway` | `partial-slice（已实现切片）` |
| `CLIENT SETNAME` | 3 | `gateway` | `partial-slice（已实现切片）` |
| `CLIENT TRACKING` | -3 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT TRACKINGINFO` | 2 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT UNBLOCK` | -3 | `extension` | `partial-slice（已实现切片）` |
| `CLIENT UNPAUSE` | 2 | `extension` | `partial-slice（已实现切片）` |
| `ECHO` | 2 | `gateway` | `partial-slice（已实现切片）` |
| `HELLO` | -1 | `gateway` | `partial-slice（已实现切片）` |
| `PING` | -1 | `gateway` | `partial-slice（已实现切片）` |
| `QUIT` | -1 | `gateway` | `partial-slice（已实现切片）` |
| `RESET` | 1 | `gateway` | `partial-slice（已实现切片）` |
| `SELECT` | 2 | `gateway` | `partial-slice（已实现切片）` |

## 服务器 {#server}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `ACL` | -2 | `extension` | `partial-slice（已实现切片）` |
| `ACL CAT` | -2 | `extension` | `partial-slice（已实现切片）` |
| `ACL DELUSER` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ACL DRYRUN` | -4 | `extension` | `partial-slice（已实现切片）` |
| `ACL GENPASS` | -2 | `extension` | `partial-slice（已实现切片）` |
| `ACL GETUSER` | 3 | `extension` | `partial-slice（已实现切片）` |
| `ACL HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `ACL LIST` | 2 | `extension` | `partial-slice（已实现切片）` |
| `ACL LOAD` | 2 | `extension` | `partial-slice（已实现切片）` |
| `ACL LOG` | -2 | `extension` | `partial-slice（已实现切片）` |
| `ACL SAVE` | 2 | `extension` | `partial-slice（已实现切片）` |
| `ACL SETUSER` | -3 | `extension` | `partial-slice（已实现切片）` |
| `ACL USERS` | 2 | `extension` | `partial-slice（已实现切片）` |
| `ACL WHOAMI` | 2 | `extension` | `partial-slice（已实现切片）` |
| `BGREWRITEAOF` | 1 | `extension` | `pending（未实现）` |
| `BGSAVE` | -1 | `extension` | `pending（未实现）` |
| `COMMAND` | -1 | `extension` | `partial-slice（已实现切片）` |
| `COMMAND COUNT` | 2 | `extension` | `partial-slice（已实现切片）` |
| `COMMAND DOCS` | -2 | `extension` | `partial-slice（已实现切片）` |
| `COMMAND GETKEYS` | -3 | `extension` | `partial-slice（已实现切片）` |
| `COMMAND GETKEYSANDFLAGS` | -3 | `extension` | `partial-slice（已实现切片）` |
| `COMMAND HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `COMMAND INFO` | -2 | `extension` | `partial-slice（已实现切片）` |
| `COMMAND LIST` | -2 | `extension` | `partial-slice（已实现切片）` |
| `CONFIG` | -2 | `extension` | `partial-slice（已实现切片）` |
| `CONFIG GET` | -3 | `extension` | `partial-slice（已实现切片）` |
| `CONFIG HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `CONFIG RESETSTAT` | 2 | `extension` | `partial-slice（已实现切片）` |
| `CONFIG REWRITE` | 2 | `extension` | `partial-slice（已实现切片）` |
| `CONFIG SET` | -4 | `extension` | `partial-slice（已实现切片）` |
| `DBSIZE` | 1 | `extension` | `partial-slice（已实现切片）` |
| `DEBUG` | -2 | `extension` | `partial-slice（已实现切片）` |
| `FAILOVER` | -1 | `extension` | `pending（未实现）` |
| `FLUSHALL` | -1 | `extension` | `partial-slice（已实现切片）` |
| `FLUSHDB` | -1 | `extension` | `partial-slice（已实现切片）` |
| `INFO` | -1 | `extension` | `partial-slice（已实现切片）` |
| `LASTSAVE` | 1 | `extension` | `partial-slice（已实现切片）` |
| `LATENCY` | -2 | `extension` | `partial-slice（已实现切片）` |
| `LATENCY DOCTOR` | 2 | `extension` | `partial-slice（已实现切片）` |
| `LATENCY GRAPH` | 3 | `extension` | `partial-slice（已实现切片）` |
| `LATENCY HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `LATENCY HISTOGRAM` | -2 | `extension` | `partial-slice（已实现切片）` |
| `LATENCY HISTORY` | 3 | `extension` | `partial-slice（已实现切片）` |
| `LATENCY LATEST` | 2 | `extension` | `partial-slice（已实现切片）` |
| `LATENCY RESET` | -2 | `extension` | `partial-slice（已实现切片）` |
| `LOLWUT` | -1 | `extension` | `partial-slice（已实现切片）` |
| `MEMORY` | -2 | `extension` | `partial-slice（已实现切片）` |
| `MEMORY DOCTOR` | 2 | `extension` | `partial-slice（已实现切片）` |
| `MEMORY HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `MEMORY MALLOC-STATS` | 2 | `extension` | `partial-slice（已实现切片）` |
| `MEMORY PURGE` | 2 | `extension` | `partial-slice（已实现切片）` |
| `MEMORY STATS` | 2 | `extension` | `partial-slice（已实现切片）` |
| `MEMORY USAGE` | -3 | `extension` | `partial-slice（已实现切片）` |
| `MODULE` | -2 | `extension` | `partial-slice（已实现切片）` |
| `MODULE HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `MODULE LIST` | 2 | `extension` | `partial-slice（已实现切片）` |
| `MODULE LOAD` | -3 | `extension` | `pending（未实现）` |
| `MODULE LOADEX` | -3 | `extension` | `pending（未实现）` |
| `MODULE UNLOAD` | 3 | `extension` | `pending（未实现）` |
| `MONITOR` | 1 | `extension` | `partial-slice（已实现切片）` |
| `PSYNC` | -3 | `extension` | `pending（未实现）` |
| `REPLCONF` | -1 | `extension` | `pending（未实现）` |
| `REPLICAOF` | 3 | `extension` | `pending（未实现）` |
| `RESTORE-ASKING` | -4 | `extension` | `pending（未实现）` |
| `ROLE` | 1 | `extension` | `partial-slice（已实现切片）` |
| `SAVE` | 1 | `extension` | `pending（未实现）` |
| `SHUTDOWN` | -1 | `extension` | `pending（未实现）` |
| `SLAVEOF` | 3 | `extension` | `pending（未实现）` |
| `SLOWLOG` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SLOWLOG GET` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SLOWLOG HELP` | 2 | `extension` | `partial-slice（已实现切片）` |
| `SLOWLOG LEN` | 2 | `extension` | `partial-slice（已实现切片）` |
| `SLOWLOG RESET` | 2 | `extension` | `partial-slice（已实现切片）` |
| `SWAPDB` | 3 | `extension` | `partial-slice（已实现切片）` |
| `SYNC` | 1 | `extension` | `pending（未实现）` |
| `TIME` | 1 | `extension` | `partial-slice（已实现切片）` |

## 集群（Cluster） {#cluster}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `ASKING` | 1 | `extension` | `pending（未实现）` |
| `CLUSTER` | -2 | `extension` | `pending（未实现）` |
| `CLUSTER ADDSLOTS` | -3 | `extension` | `pending（未实现）` |
| `CLUSTER ADDSLOTSRANGE` | -4 | `extension` | `pending（未实现）` |
| `CLUSTER BUMPEPOCH` | 2 | `extension` | `pending（未实现）` |
| `CLUSTER COUNT-FAILURE-REPORTS` | 3 | `extension` | `pending（未实现）` |
| `CLUSTER COUNTKEYSINSLOT` | 3 | `extension` | `pending（未实现）` |
| `CLUSTER DELSLOTS` | -3 | `extension` | `pending（未实现）` |
| `CLUSTER DELSLOTSRANGE` | -4 | `extension` | `pending（未实现）` |
| `CLUSTER FAILOVER` | -2 | `extension` | `pending（未实现）` |
| `CLUSTER FLUSHSLOTS` | 2 | `extension` | `pending（未实现）` |
| `CLUSTER FORGET` | 3 | `extension` | `pending（未实现）` |
| `CLUSTER GETKEYSINSLOT` | 4 | `extension` | `pending（未实现）` |
| `CLUSTER HELP` | 2 | `extension` | `pending（未实现）` |
| `CLUSTER INFO` | 2 | `extension` | `pending（未实现）` |
| `CLUSTER KEYSLOT` | 3 | `extension` | `pending（未实现）` |
| `CLUSTER LINKS` | 2 | `extension` | `pending（未实现）` |
| `CLUSTER MEET` | -4 | `extension` | `pending（未实现）` |
| `CLUSTER MYID` | 2 | `extension` | `pending（未实现）` |
| `CLUSTER MYSHARDID` | 2 | `extension` | `pending（未实现）` |
| `CLUSTER NODES` | 2 | `extension` | `pending（未实现）` |
| `CLUSTER REPLICAS` | 3 | `extension` | `pending（未实现）` |
| `CLUSTER REPLICATE` | 3 | `extension` | `pending（未实现）` |
| `CLUSTER RESET` | -2 | `extension` | `pending（未实现）` |
| `CLUSTER SAVECONFIG` | 2 | `extension` | `pending（未实现）` |
| `CLUSTER SET-CONFIG-EPOCH` | 3 | `extension` | `pending（未实现）` |
| `CLUSTER SETSLOT` | -4 | `extension` | `pending（未实现）` |
| `CLUSTER SHARDS` | 2 | `extension` | `pending（未实现）` |
| `CLUSTER SLAVES` | 3 | `extension` | `pending（未实现）` |
| `CLUSTER SLOTS` | 2 | `extension` | `pending（未实现）` |
| `READONLY` | 1 | `extension` | `pending（未实现）` |
| `READWRITE` | 1 | `extension` | `pending（未实现）` |

## 哨兵（Sentinel） {#sentinel}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `SENTINEL` | -2 | `extension` | `pending（未实现）` |
| `SENTINEL CKQUORUM` | 3 | `extension` | `pending（未实现）` |
| `SENTINEL CONFIG` | -4 | `extension` | `pending（未实现）` |
| `SENTINEL DEBUG` | -2 | `extension` | `pending（未实现）` |
| `SENTINEL FAILOVER` | 3 | `extension` | `pending（未实现）` |
| `SENTINEL FLUSHCONFIG` | 2 | `extension` | `pending（未实现）` |
| `SENTINEL GET-MASTER-ADDR-BY-NAME` | 3 | `extension` | `pending（未实现）` |
| `SENTINEL HELP` | 2 | `extension` | `pending（未实现）` |
| `SENTINEL INFO-CACHE` | -3 | `extension` | `pending（未实现）` |
| `SENTINEL IS-MASTER-DOWN-BY-ADDR` | 6 | `extension` | `pending（未实现）` |
| `SENTINEL MASTER` | 3 | `extension` | `pending（未实现）` |
| `SENTINEL MASTERS` | 2 | `extension` | `pending（未实现）` |
| `SENTINEL MONITOR` | 6 | `extension` | `pending（未实现）` |
| `SENTINEL MYID` | 2 | `extension` | `pending（未实现）` |
| `SENTINEL PENDING-SCRIPTS` | 2 | `extension` | `pending（未实现）` |
| `SENTINEL REMOVE` | 3 | `extension` | `pending（未实现）` |
| `SENTINEL REPLICAS` | 3 | `extension` | `pending（未实现）` |
| `SENTINEL RESET` | 3 | `extension` | `pending（未实现）` |
| `SENTINEL SENTINELS` | 3 | `extension` | `pending（未实现）` |
| `SENTINEL SET` | -5 | `extension` | `pending（未实现）` |
| `SENTINEL SIMULATE-FAILURE` | -3 | `extension` | `pending（未实现）` |
| `SENTINEL SLAVES` | 3 | `extension` | `pending（未实现）` |

## 脚本（Scripting） {#scripting}

{.wide}
| 命令 | 参数数量 | 执行位置 | 实现状态 |
| --- | ---: | --- | --- |
| `EVAL` | -3 | `extension` | `pending（未实现）` |
| `EVALSHA` | -3 | `extension` | `pending（未实现）` |
| `EVALSHA_RO` | -3 | `extension` | `pending（未实现）` |
| `EVAL_RO` | -3 | `extension` | `pending（未实现）` |
| `FCALL` | -3 | `extension` | `pending（未实现）` |
| `FCALL_RO` | -3 | `extension` | `pending（未实现）` |
| `FUNCTION` | -2 | `extension` | `partial-slice（已实现切片）` |
| `FUNCTION DELETE` | 3 | `extension` | `pending（未实现）` |
| `FUNCTION DUMP` | 2 | `extension` | `pending（未实现）` |
| `FUNCTION FLUSH` | -2 | `extension` | `partial-slice（已实现切片）` |
| `FUNCTION HELP` | 2 | `extension` | `pending（未实现）` |
| `FUNCTION KILL` | 2 | `extension` | `pending（未实现）` |
| `FUNCTION LIST` | -2 | `extension` | `pending（未实现）` |
| `FUNCTION LOAD` | -3 | `extension` | `pending（未实现）` |
| `FUNCTION RESTORE` | -3 | `extension` | `pending（未实现）` |
| `FUNCTION STATS` | 2 | `extension` | `pending（未实现）` |
| `SCRIPT` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SCRIPT DEBUG` | 3 | `extension` | `pending（未实现）` |
| `SCRIPT EXISTS` | -3 | `extension` | `pending（未实现）` |
| `SCRIPT FLUSH` | -2 | `extension` | `partial-slice（已实现切片）` |
| `SCRIPT HELP` | 2 | `extension` | `pending（未实现）` |
| `SCRIPT KILL` | 2 | `extension` | `pending（未实现）` |
| `SCRIPT LOAD` | 3 | `extension` | `pending（未实现）` |
