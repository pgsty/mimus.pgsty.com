---
title: "Commands"
description: "The Redis 7.2.4 command inventory with implementation state per family."
weight: 10
icon: fa-solid fa-list
---

This page is generated from `spec/commands.json` in the `pgredis` repository (`v0.1.0-rc1`, schema `0.54`, commit `11411411d72ab45456904cc602cefbb13b68ff25`), which tracks 392 Redis 7.2.4 command and subcommand entries:

- **305 entries** are marked `partial-slice` (implemented in the C extension, Go gateway, or both).
- **87 entries** are marked `pending` (32 Cluster, 22 Sentinel, 19 Scripting, and 14 Server commands that return explicit unsupported errors).
- All 392 entries carry `compatibility_verified: false` in the specification file: `partial-slice` records implementation presence, not full certification. See [Compatibility](/docs/redis/compatibility/) and [Status](/docs/redis/status/) for dated test results.

In the arity column, a positive integer is the exact argument count including the command word, and a negative integer is the minimum argument count (for example, `-3` for `SET` means at least command, key, and value).

## Summary by family {#summary}

{.wide}
| Family | Total | `partial-slice` | `pending` | Execution owner |
| --- | ---: | ---: | ---: | --- |
| [String](#string) | 22 | 22 | 0 | `extension` |
| [Hash](#hash) | 16 | 16 | 0 | `extension` |
| [List](#list) | 22 | 22 | 0 | `extension` |
| [Set](#set) | 17 | 17 | 0 | `extension` |
| [Sorted set](#sorted-set) | 35 | 35 | 0 | `extension` |
| [Stream](#stream) | 25 | 25 | 0 | `extension` |
| [Bitmap](#bitmap) | 7 | 7 | 0 | `extension` |
| [GEO](#geo) | 10 | 10 | 0 | `extension` |
| [HyperLogLog](#hyperloglog) | 5 | 5 | 0 | `extension` |
| [Keyspace](#generic) | 34 | 34 | 0 | `extension` |
| [Transactions](#transactions) | 5 | 5 | 0 | `gateway+extension` |
| [Pub/Sub](#pubsub) | 15 | 15 | 0 | `extension` |
| [Connection](#connection) | 26 | 26 | 0 | `extension`, `gateway`, `gateway+extension` |
| [Server](#server) | 76 | 62 | 14 | `extension` |
| [Cluster](#cluster) | 32 | 0 | 32 | `extension` |
| [Sentinel](#sentinel) | 22 | 0 | 22 | `extension` |
| [Scripting](#scripting) | 23 | 4 | 19 | `extension` |
{.wide .expand}

## String {#string}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `APPEND` | 3 | `extension` | `partial-slice` |
| `DECR` | 2 | `extension` | `partial-slice` |
| `DECRBY` | 3 | `extension` | `partial-slice` |
| `GET` | 2 | `extension` | `partial-slice` |
| `GETDEL` | 2 | `extension` | `partial-slice` |
| `GETEX` | -2 | `extension` | `partial-slice` |
| `GETRANGE` | 4 | `extension` | `partial-slice` |
| `GETSET` | 3 | `extension` | `partial-slice` |
| `INCR` | 2 | `extension` | `partial-slice` |
| `INCRBY` | 3 | `extension` | `partial-slice` |
| `INCRBYFLOAT` | 3 | `extension` | `partial-slice` |
| `LCS` | -3 | `extension` | `partial-slice` |
| `MGET` | -2 | `extension` | `partial-slice` |
| `MSET` | -3 | `extension` | `partial-slice` |
| `MSETNX` | -3 | `extension` | `partial-slice` |
| `PSETEX` | 4 | `extension` | `partial-slice` |
| `SET` | -3 | `extension` | `partial-slice` |
| `SETEX` | 4 | `extension` | `partial-slice` |
| `SETNX` | 3 | `extension` | `partial-slice` |
| `SETRANGE` | 4 | `extension` | `partial-slice` |
| `STRLEN` | 2 | `extension` | `partial-slice` |
| `SUBSTR` | 4 | `extension` | `partial-slice` |

## Hash {#hash}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `HDEL` | -3 | `extension` | `partial-slice` |
| `HEXISTS` | 3 | `extension` | `partial-slice` |
| `HGET` | 3 | `extension` | `partial-slice` |
| `HGETALL` | 2 | `extension` | `partial-slice` |
| `HINCRBY` | 4 | `extension` | `partial-slice` |
| `HINCRBYFLOAT` | 4 | `extension` | `partial-slice` |
| `HKEYS` | 2 | `extension` | `partial-slice` |
| `HLEN` | 2 | `extension` | `partial-slice` |
| `HMGET` | -3 | `extension` | `partial-slice` |
| `HMSET` | -4 | `extension` | `partial-slice` |
| `HRANDFIELD` | -2 | `extension` | `partial-slice` |
| `HSCAN` | -3 | `extension` | `partial-slice` |
| `HSET` | -4 | `extension` | `partial-slice` |
| `HSETNX` | 4 | `extension` | `partial-slice` |
| `HSTRLEN` | 3 | `extension` | `partial-slice` |
| `HVALS` | 2 | `extension` | `partial-slice` |

## List {#list}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `BLMOVE` | 6 | `extension` | `partial-slice` |
| `BLMPOP` | -5 | `extension` | `partial-slice` |
| `BLPOP` | -3 | `extension` | `partial-slice` |
| `BRPOP` | -3 | `extension` | `partial-slice` |
| `BRPOPLPUSH` | 4 | `extension` | `partial-slice` |
| `LINDEX` | 3 | `extension` | `partial-slice` |
| `LINSERT` | 5 | `extension` | `partial-slice` |
| `LLEN` | 2 | `extension` | `partial-slice` |
| `LMOVE` | 5 | `extension` | `partial-slice` |
| `LMPOP` | -4 | `extension` | `partial-slice` |
| `LPOP` | -2 | `extension` | `partial-slice` |
| `LPOS` | -3 | `extension` | `partial-slice` |
| `LPUSH` | -3 | `extension` | `partial-slice` |
| `LPUSHX` | -3 | `extension` | `partial-slice` |
| `LRANGE` | 4 | `extension` | `partial-slice` |
| `LREM` | 4 | `extension` | `partial-slice` |
| `LSET` | 4 | `extension` | `partial-slice` |
| `LTRIM` | 4 | `extension` | `partial-slice` |
| `RPOP` | -2 | `extension` | `partial-slice` |
| `RPOPLPUSH` | 3 | `extension` | `partial-slice` |
| `RPUSH` | -3 | `extension` | `partial-slice` |
| `RPUSHX` | -3 | `extension` | `partial-slice` |

## Set {#set}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `SADD` | -3 | `extension` | `partial-slice` |
| `SCARD` | 2 | `extension` | `partial-slice` |
| `SDIFF` | -2 | `extension` | `partial-slice` |
| `SDIFFSTORE` | -3 | `extension` | `partial-slice` |
| `SINTER` | -2 | `extension` | `partial-slice` |
| `SINTERCARD` | -3 | `extension` | `partial-slice` |
| `SINTERSTORE` | -3 | `extension` | `partial-slice` |
| `SISMEMBER` | 3 | `extension` | `partial-slice` |
| `SMEMBERS` | 2 | `extension` | `partial-slice` |
| `SMISMEMBER` | -3 | `extension` | `partial-slice` |
| `SMOVE` | 4 | `extension` | `partial-slice` |
| `SPOP` | -2 | `extension` | `partial-slice` |
| `SRANDMEMBER` | -2 | `extension` | `partial-slice` |
| `SREM` | -3 | `extension` | `partial-slice` |
| `SSCAN` | -3 | `extension` | `partial-slice` |
| `SUNION` | -2 | `extension` | `partial-slice` |
| `SUNIONSTORE` | -3 | `extension` | `partial-slice` |

## Sorted set {#sorted-set}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `BZMPOP` | -5 | `extension` | `partial-slice` |
| `BZPOPMAX` | -3 | `extension` | `partial-slice` |
| `BZPOPMIN` | -3 | `extension` | `partial-slice` |
| `ZADD` | -4 | `extension` | `partial-slice` |
| `ZCARD` | 2 | `extension` | `partial-slice` |
| `ZCOUNT` | 4 | `extension` | `partial-slice` |
| `ZDIFF` | -3 | `extension` | `partial-slice` |
| `ZDIFFSTORE` | -4 | `extension` | `partial-slice` |
| `ZINCRBY` | 4 | `extension` | `partial-slice` |
| `ZINTER` | -3 | `extension` | `partial-slice` |
| `ZINTERCARD` | -3 | `extension` | `partial-slice` |
| `ZINTERSTORE` | -4 | `extension` | `partial-slice` |
| `ZLEXCOUNT` | 4 | `extension` | `partial-slice` |
| `ZMPOP` | -4 | `extension` | `partial-slice` |
| `ZMSCORE` | -3 | `extension` | `partial-slice` |
| `ZPOPMAX` | -2 | `extension` | `partial-slice` |
| `ZPOPMIN` | -2 | `extension` | `partial-slice` |
| `ZRANDMEMBER` | -2 | `extension` | `partial-slice` |
| `ZRANGE` | -4 | `extension` | `partial-slice` |
| `ZRANGEBYLEX` | -4 | `extension` | `partial-slice` |
| `ZRANGEBYSCORE` | -4 | `extension` | `partial-slice` |
| `ZRANGESTORE` | -5 | `extension` | `partial-slice` |
| `ZRANK` | -3 | `extension` | `partial-slice` |
| `ZREM` | -3 | `extension` | `partial-slice` |
| `ZREMRANGEBYLEX` | 4 | `extension` | `partial-slice` |
| `ZREMRANGEBYRANK` | 4 | `extension` | `partial-slice` |
| `ZREMRANGEBYSCORE` | 4 | `extension` | `partial-slice` |
| `ZREVRANGE` | -4 | `extension` | `partial-slice` |
| `ZREVRANGEBYLEX` | -4 | `extension` | `partial-slice` |
| `ZREVRANGEBYSCORE` | -4 | `extension` | `partial-slice` |
| `ZREVRANK` | -3 | `extension` | `partial-slice` |
| `ZSCAN` | -3 | `extension` | `partial-slice` |
| `ZSCORE` | 3 | `extension` | `partial-slice` |
| `ZUNION` | -3 | `extension` | `partial-slice` |
| `ZUNIONSTORE` | -4 | `extension` | `partial-slice` |

## Stream {#stream}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `XACK` | -4 | `extension` | `partial-slice` |
| `XADD` | -5 | `extension` | `partial-slice` |
| `XAUTOCLAIM` | -6 | `extension` | `partial-slice` |
| `XCLAIM` | -6 | `extension` | `partial-slice` |
| `XDEL` | -3 | `extension` | `partial-slice` |
| `XGROUP` | -2 | `extension` | `partial-slice` |
| `XGROUP CREATE` | -5 | `extension` | `partial-slice` |
| `XGROUP CREATECONSUMER` | 5 | `extension` | `partial-slice` |
| `XGROUP DELCONSUMER` | 5 | `extension` | `partial-slice` |
| `XGROUP DESTROY` | 4 | `extension` | `partial-slice` |
| `XGROUP HELP` | 2 | `extension` | `partial-slice` |
| `XGROUP SETID` | -5 | `extension` | `partial-slice` |
| `XINFO` | -2 | `extension` | `partial-slice` |
| `XINFO CONSUMERS` | 4 | `extension` | `partial-slice` |
| `XINFO GROUPS` | 3 | `extension` | `partial-slice` |
| `XINFO HELP` | 2 | `extension` | `partial-slice` |
| `XINFO STREAM` | -3 | `extension` | `partial-slice` |
| `XLEN` | 2 | `extension` | `partial-slice` |
| `XPENDING` | -3 | `extension` | `partial-slice` |
| `XRANGE` | -4 | `extension` | `partial-slice` |
| `XREAD` | -4 | `extension` | `partial-slice` |
| `XREADGROUP` | -7 | `extension` | `partial-slice` |
| `XREVRANGE` | -4 | `extension` | `partial-slice` |
| `XSETID` | -3 | `extension` | `partial-slice` |
| `XTRIM` | -4 | `extension` | `partial-slice` |

## Bitmap {#bitmap}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `BITCOUNT` | -2 | `extension` | `partial-slice` |
| `BITFIELD` | -2 | `extension` | `partial-slice` |
| `BITFIELD_RO` | -2 | `extension` | `partial-slice` |
| `BITOP` | -4 | `extension` | `partial-slice` |
| `BITPOS` | -3 | `extension` | `partial-slice` |
| `GETBIT` | 3 | `extension` | `partial-slice` |
| `SETBIT` | 4 | `extension` | `partial-slice` |

## GEO {#geo}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `GEOADD` | -5 | `extension` | `partial-slice` |
| `GEODIST` | -4 | `extension` | `partial-slice` |
| `GEOHASH` | -2 | `extension` | `partial-slice` |
| `GEOPOS` | -2 | `extension` | `partial-slice` |
| `GEORADIUS` | -6 | `extension` | `partial-slice` |
| `GEORADIUSBYMEMBER` | -5 | `extension` | `partial-slice` |
| `GEORADIUSBYMEMBER_RO` | -5 | `extension` | `partial-slice` |
| `GEORADIUS_RO` | -6 | `extension` | `partial-slice` |
| `GEOSEARCH` | -7 | `extension` | `partial-slice` |
| `GEOSEARCHSTORE` | -8 | `extension` | `partial-slice` |

## HyperLogLog {#hyperloglog}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `PFADD` | -2 | `extension` | `partial-slice` |
| `PFCOUNT` | -2 | `extension` | `partial-slice` |
| `PFDEBUG` | 3 | `extension` | `partial-slice` |
| `PFMERGE` | -2 | `extension` | `partial-slice` |
| `PFSELFTEST` | 1 | `extension` | `partial-slice` |

## Keyspace {#generic}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `COPY` | -3 | `extension` | `partial-slice` |
| `DEL` | -2 | `extension` | `partial-slice` |
| `DUMP` | 2 | `extension` | `partial-slice` |
| `EXISTS` | -2 | `extension` | `partial-slice` |
| `EXPIRE` | -3 | `extension` | `partial-slice` |
| `EXPIREAT` | -3 | `extension` | `partial-slice` |
| `EXPIRETIME` | 2 | `extension` | `partial-slice` |
| `KEYS` | 2 | `extension` | `partial-slice` |
| `MIGRATE` | -6 | `extension` | `partial-slice` |
| `MOVE` | 3 | `extension` | `partial-slice` |
| `OBJECT` | -2 | `extension` | `partial-slice` |
| `OBJECT ENCODING` | 3 | `extension` | `partial-slice` |
| `OBJECT FREQ` | 3 | `extension` | `partial-slice` |
| `OBJECT HELP` | 2 | `extension` | `partial-slice` |
| `OBJECT IDLETIME` | 3 | `extension` | `partial-slice` |
| `OBJECT REFCOUNT` | 3 | `extension` | `partial-slice` |
| `PERSIST` | 2 | `extension` | `partial-slice` |
| `PEXPIRE` | -3 | `extension` | `partial-slice` |
| `PEXPIREAT` | -3 | `extension` | `partial-slice` |
| `PEXPIRETIME` | 2 | `extension` | `partial-slice` |
| `PTTL` | 2 | `extension` | `partial-slice` |
| `RANDOMKEY` | 1 | `extension` | `partial-slice` |
| `RENAME` | 3 | `extension` | `partial-slice` |
| `RENAMENX` | 3 | `extension` | `partial-slice` |
| `RESTORE` | -4 | `extension` | `partial-slice` |
| `SCAN` | -2 | `extension` | `partial-slice` |
| `SORT` | -2 | `extension` | `partial-slice` |
| `SORT_RO` | -2 | `extension` | `partial-slice` |
| `TOUCH` | -2 | `extension` | `partial-slice` |
| `TTL` | 2 | `extension` | `partial-slice` |
| `TYPE` | 2 | `extension` | `partial-slice` |
| `UNLINK` | -2 | `extension` | `partial-slice` |
| `WAIT` | 3 | `extension` | `partial-slice` |
| `WAITAOF` | 4 | `extension` | `partial-slice` |

## Transactions {#transactions}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `DISCARD` | 1 | `gateway+extension` | `partial-slice` |
| `EXEC` | 1 | `gateway+extension` | `partial-slice` |
| `MULTI` | 1 | `gateway+extension` | `partial-slice` |
| `UNWATCH` | 1 | `gateway+extension` | `partial-slice` |
| `WATCH` | -2 | `gateway+extension` | `partial-slice` |

## Pub/Sub {#pubsub}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `PSUBSCRIBE` | -2 | `extension` | `partial-slice` |
| `PUBLISH` | 3 | `extension` | `partial-slice` |
| `PUBSUB` | -2 | `extension` | `partial-slice` |
| `PUBSUB CHANNELS` | -2 | `extension` | `partial-slice` |
| `PUBSUB HELP` | 2 | `extension` | `partial-slice` |
| `PUBSUB NUMPAT` | 2 | `extension` | `partial-slice` |
| `PUBSUB NUMSUB` | -2 | `extension` | `partial-slice` |
| `PUBSUB SHARDCHANNELS` | -2 | `extension` | `partial-slice` |
| `PUBSUB SHARDNUMSUB` | -2 | `extension` | `partial-slice` |
| `PUNSUBSCRIBE` | -1 | `extension` | `partial-slice` |
| `SPUBLISH` | 3 | `extension` | `partial-slice` |
| `SSUBSCRIBE` | -2 | `extension` | `partial-slice` |
| `SUBSCRIBE` | -2 | `extension` | `partial-slice` |
| `SUNSUBSCRIBE` | -1 | `extension` | `partial-slice` |
| `UNSUBSCRIBE` | -1 | `extension` | `partial-slice` |

## Connection {#connection}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `AUTH` | -2 | `gateway` | `partial-slice` |
| `CLIENT` | -2 | `extension` | `partial-slice` |
| `CLIENT CACHING` | 3 | `extension` | `partial-slice` |
| `CLIENT GETNAME` | 2 | `gateway` | `partial-slice` |
| `CLIENT GETREDIR` | 2 | `extension` | `partial-slice` |
| `CLIENT HELP` | 2 | `extension` | `partial-slice` |
| `CLIENT ID` | 2 | `extension` | `partial-slice` |
| `CLIENT INFO` | 2 | `extension` | `partial-slice` |
| `CLIENT KILL` | -3 | `extension` | `partial-slice` |
| `CLIENT LIST` | -2 | `extension` | `partial-slice` |
| `CLIENT NO-EVICT` | 3 | `extension` | `partial-slice` |
| `CLIENT NO-TOUCH` | 3 | `gateway+extension` | `partial-slice` |
| `CLIENT PAUSE` | -3 | `extension` | `partial-slice` |
| `CLIENT REPLY` | 3 | `extension` | `partial-slice` |
| `CLIENT SETINFO` | 4 | `gateway` | `partial-slice` |
| `CLIENT SETNAME` | 3 | `gateway` | `partial-slice` |
| `CLIENT TRACKING` | -3 | `extension` | `partial-slice` |
| `CLIENT TRACKINGINFO` | 2 | `extension` | `partial-slice` |
| `CLIENT UNBLOCK` | -3 | `extension` | `partial-slice` |
| `CLIENT UNPAUSE` | 2 | `extension` | `partial-slice` |
| `ECHO` | 2 | `gateway` | `partial-slice` |
| `HELLO` | -1 | `gateway` | `partial-slice` |
| `PING` | -1 | `gateway` | `partial-slice` |
| `QUIT` | -1 | `gateway` | `partial-slice` |
| `RESET` | 1 | `gateway` | `partial-slice` |
| `SELECT` | 2 | `gateway` | `partial-slice` |

## Server {#server}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `ACL` | -2 | `extension` | `partial-slice` |
| `ACL CAT` | -2 | `extension` | `partial-slice` |
| `ACL DELUSER` | -3 | `extension` | `partial-slice` |
| `ACL DRYRUN` | -4 | `extension` | `partial-slice` |
| `ACL GENPASS` | -2 | `extension` | `partial-slice` |
| `ACL GETUSER` | 3 | `extension` | `partial-slice` |
| `ACL HELP` | 2 | `extension` | `partial-slice` |
| `ACL LIST` | 2 | `extension` | `partial-slice` |
| `ACL LOAD` | 2 | `extension` | `partial-slice` |
| `ACL LOG` | -2 | `extension` | `partial-slice` |
| `ACL SAVE` | 2 | `extension` | `partial-slice` |
| `ACL SETUSER` | -3 | `extension` | `partial-slice` |
| `ACL USERS` | 2 | `extension` | `partial-slice` |
| `ACL WHOAMI` | 2 | `extension` | `partial-slice` |
| `BGREWRITEAOF` | 1 | `extension` | `pending` |
| `BGSAVE` | -1 | `extension` | `pending` |
| `COMMAND` | -1 | `extension` | `partial-slice` |
| `COMMAND COUNT` | 2 | `extension` | `partial-slice` |
| `COMMAND DOCS` | -2 | `extension` | `partial-slice` |
| `COMMAND GETKEYS` | -3 | `extension` | `partial-slice` |
| `COMMAND GETKEYSANDFLAGS` | -3 | `extension` | `partial-slice` |
| `COMMAND HELP` | 2 | `extension` | `partial-slice` |
| `COMMAND INFO` | -2 | `extension` | `partial-slice` |
| `COMMAND LIST` | -2 | `extension` | `partial-slice` |
| `CONFIG` | -2 | `extension` | `partial-slice` |
| `CONFIG GET` | -3 | `extension` | `partial-slice` |
| `CONFIG HELP` | 2 | `extension` | `partial-slice` |
| `CONFIG RESETSTAT` | 2 | `extension` | `partial-slice` |
| `CONFIG REWRITE` | 2 | `extension` | `partial-slice` |
| `CONFIG SET` | -4 | `extension` | `partial-slice` |
| `DBSIZE` | 1 | `extension` | `partial-slice` |
| `DEBUG` | -2 | `extension` | `partial-slice` |
| `FAILOVER` | -1 | `extension` | `pending` |
| `FLUSHALL` | -1 | `extension` | `partial-slice` |
| `FLUSHDB` | -1 | `extension` | `partial-slice` |
| `INFO` | -1 | `extension` | `partial-slice` |
| `LASTSAVE` | 1 | `extension` | `partial-slice` |
| `LATENCY` | -2 | `extension` | `partial-slice` |
| `LATENCY DOCTOR` | 2 | `extension` | `partial-slice` |
| `LATENCY GRAPH` | 3 | `extension` | `partial-slice` |
| `LATENCY HELP` | 2 | `extension` | `partial-slice` |
| `LATENCY HISTOGRAM` | -2 | `extension` | `partial-slice` |
| `LATENCY HISTORY` | 3 | `extension` | `partial-slice` |
| `LATENCY LATEST` | 2 | `extension` | `partial-slice` |
| `LATENCY RESET` | -2 | `extension` | `partial-slice` |
| `LOLWUT` | -1 | `extension` | `partial-slice` |
| `MEMORY` | -2 | `extension` | `partial-slice` |
| `MEMORY DOCTOR` | 2 | `extension` | `partial-slice` |
| `MEMORY HELP` | 2 | `extension` | `partial-slice` |
| `MEMORY MALLOC-STATS` | 2 | `extension` | `partial-slice` |
| `MEMORY PURGE` | 2 | `extension` | `partial-slice` |
| `MEMORY STATS` | 2 | `extension` | `partial-slice` |
| `MEMORY USAGE` | -3 | `extension` | `partial-slice` |
| `MODULE` | -2 | `extension` | `partial-slice` |
| `MODULE HELP` | 2 | `extension` | `partial-slice` |
| `MODULE LIST` | 2 | `extension` | `partial-slice` |
| `MODULE LOAD` | -3 | `extension` | `pending` |
| `MODULE LOADEX` | -3 | `extension` | `pending` |
| `MODULE UNLOAD` | 3 | `extension` | `pending` |
| `MONITOR` | 1 | `extension` | `partial-slice` |
| `PSYNC` | -3 | `extension` | `pending` |
| `REPLCONF` | -1 | `extension` | `pending` |
| `REPLICAOF` | 3 | `extension` | `pending` |
| `RESTORE-ASKING` | -4 | `extension` | `pending` |
| `ROLE` | 1 | `extension` | `partial-slice` |
| `SAVE` | 1 | `extension` | `pending` |
| `SHUTDOWN` | -1 | `extension` | `pending` |
| `SLAVEOF` | 3 | `extension` | `pending` |
| `SLOWLOG` | -2 | `extension` | `partial-slice` |
| `SLOWLOG GET` | -2 | `extension` | `partial-slice` |
| `SLOWLOG HELP` | 2 | `extension` | `partial-slice` |
| `SLOWLOG LEN` | 2 | `extension` | `partial-slice` |
| `SLOWLOG RESET` | 2 | `extension` | `partial-slice` |
| `SWAPDB` | 3 | `extension` | `partial-slice` |
| `SYNC` | 1 | `extension` | `pending` |
| `TIME` | 1 | `extension` | `partial-slice` |

## Cluster {#cluster}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `ASKING` | 1 | `extension` | `pending` |
| `CLUSTER` | -2 | `extension` | `pending` |
| `CLUSTER ADDSLOTS` | -3 | `extension` | `pending` |
| `CLUSTER ADDSLOTSRANGE` | -4 | `extension` | `pending` |
| `CLUSTER BUMPEPOCH` | 2 | `extension` | `pending` |
| `CLUSTER COUNT-FAILURE-REPORTS` | 3 | `extension` | `pending` |
| `CLUSTER COUNTKEYSINSLOT` | 3 | `extension` | `pending` |
| `CLUSTER DELSLOTS` | -3 | `extension` | `pending` |
| `CLUSTER DELSLOTSRANGE` | -4 | `extension` | `pending` |
| `CLUSTER FAILOVER` | -2 | `extension` | `pending` |
| `CLUSTER FLUSHSLOTS` | 2 | `extension` | `pending` |
| `CLUSTER FORGET` | 3 | `extension` | `pending` |
| `CLUSTER GETKEYSINSLOT` | 4 | `extension` | `pending` |
| `CLUSTER HELP` | 2 | `extension` | `pending` |
| `CLUSTER INFO` | 2 | `extension` | `pending` |
| `CLUSTER KEYSLOT` | 3 | `extension` | `pending` |
| `CLUSTER LINKS` | 2 | `extension` | `pending` |
| `CLUSTER MEET` | -4 | `extension` | `pending` |
| `CLUSTER MYID` | 2 | `extension` | `pending` |
| `CLUSTER MYSHARDID` | 2 | `extension` | `pending` |
| `CLUSTER NODES` | 2 | `extension` | `pending` |
| `CLUSTER REPLICAS` | 3 | `extension` | `pending` |
| `CLUSTER REPLICATE` | 3 | `extension` | `pending` |
| `CLUSTER RESET` | -2 | `extension` | `pending` |
| `CLUSTER SAVECONFIG` | 2 | `extension` | `pending` |
| `CLUSTER SET-CONFIG-EPOCH` | 3 | `extension` | `pending` |
| `CLUSTER SETSLOT` | -4 | `extension` | `pending` |
| `CLUSTER SHARDS` | 2 | `extension` | `pending` |
| `CLUSTER SLAVES` | 3 | `extension` | `pending` |
| `CLUSTER SLOTS` | 2 | `extension` | `pending` |
| `READONLY` | 1 | `extension` | `pending` |
| `READWRITE` | 1 | `extension` | `pending` |

## Sentinel {#sentinel}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `SENTINEL` | -2 | `extension` | `pending` |
| `SENTINEL CKQUORUM` | 3 | `extension` | `pending` |
| `SENTINEL CONFIG` | -4 | `extension` | `pending` |
| `SENTINEL DEBUG` | -2 | `extension` | `pending` |
| `SENTINEL FAILOVER` | 3 | `extension` | `pending` |
| `SENTINEL FLUSHCONFIG` | 2 | `extension` | `pending` |
| `SENTINEL GET-MASTER-ADDR-BY-NAME` | 3 | `extension` | `pending` |
| `SENTINEL HELP` | 2 | `extension` | `pending` |
| `SENTINEL INFO-CACHE` | -3 | `extension` | `pending` |
| `SENTINEL IS-MASTER-DOWN-BY-ADDR` | 6 | `extension` | `pending` |
| `SENTINEL MASTER` | 3 | `extension` | `pending` |
| `SENTINEL MASTERS` | 2 | `extension` | `pending` |
| `SENTINEL MONITOR` | 6 | `extension` | `pending` |
| `SENTINEL MYID` | 2 | `extension` | `pending` |
| `SENTINEL PENDING-SCRIPTS` | 2 | `extension` | `pending` |
| `SENTINEL REMOVE` | 3 | `extension` | `pending` |
| `SENTINEL REPLICAS` | 3 | `extension` | `pending` |
| `SENTINEL RESET` | 3 | `extension` | `pending` |
| `SENTINEL SENTINELS` | 3 | `extension` | `pending` |
| `SENTINEL SET` | -5 | `extension` | `pending` |
| `SENTINEL SIMULATE-FAILURE` | -3 | `extension` | `pending` |
| `SENTINEL SLAVES` | 3 | `extension` | `pending` |

## Scripting {#scripting}

{.wide}
| Command | Arity | Owner | Implementation |
| --- | ---: | --- | --- |
| `EVAL` | -3 | `extension` | `pending` |
| `EVALSHA` | -3 | `extension` | `pending` |
| `EVALSHA_RO` | -3 | `extension` | `pending` |
| `EVAL_RO` | -3 | `extension` | `pending` |
| `FCALL` | -3 | `extension` | `pending` |
| `FCALL_RO` | -3 | `extension` | `pending` |
| `FUNCTION` | -2 | `extension` | `partial-slice` |
| `FUNCTION DELETE` | 3 | `extension` | `pending` |
| `FUNCTION DUMP` | 2 | `extension` | `pending` |
| `FUNCTION FLUSH` | -2 | `extension` | `partial-slice` |
| `FUNCTION HELP` | 2 | `extension` | `pending` |
| `FUNCTION KILL` | 2 | `extension` | `pending` |
| `FUNCTION LIST` | -2 | `extension` | `pending` |
| `FUNCTION LOAD` | -3 | `extension` | `pending` |
| `FUNCTION RESTORE` | -3 | `extension` | `pending` |
| `FUNCTION STATS` | 2 | `extension` | `pending` |
| `SCRIPT` | -2 | `extension` | `partial-slice` |
| `SCRIPT DEBUG` | 3 | `extension` | `pending` |
| `SCRIPT EXISTS` | -3 | `extension` | `pending` |
| `SCRIPT FLUSH` | -2 | `extension` | `partial-slice` |
| `SCRIPT HELP` | 2 | `extension` | `pending` |
| `SCRIPT KILL` | 2 | `extension` | `pending` |
| `SCRIPT LOAD` | 3 | `extension` | `pending` |
