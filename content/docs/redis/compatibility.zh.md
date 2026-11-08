---
title: "兼容性"
description: "承诺支持与 Beta 功能、不支持的 Redis 功能、行为差异与测试结果。"
weight: 30
icon: fa-solid fa-list-check
---

pgredis 0.1.0（扩展 schema `0.54`，ABI `3`）以 Redis 7.2.4 单机语义为兼容目标，并以 PostgreSQL 18 作为唯一持久存储层。它还不能原样替代所有 Redis 部署。本页列出支持分级、关键行为差异与绑定源码提交的测试结果。

## 功能范围与支持分级 {#scope}

### 承诺支持 {#supported}

承诺支持的功能纳入候选版本回归测试：

| 类别 | 范围 |
| --- | --- |
| 数据类型 | String、Hash、Set、ZSet 与 List，包括阻塞弹出（`BLPOP`、`BRPOP`、`BLMOVE`、`BRPOPLPUSH`、`BLMPOP`、`BZPOPMIN`、`BZPOPMAX`、`BZMPOP`） |
| 键空间 | TTL 与过期、`SCAN`、`SELECT`（逻辑库 `0`–`15`）、`DEL`、`EXISTS`、`TYPE`、`RENAME`、`COPY` |
| 事务 | `MULTI`、`EXEC`、`DISCARD`、`WATCH` |
| 发布与订阅 | 普通频道、模式订阅与分片 Pub/Sub（`SSUBSCRIBE`、`SPUBLISH`） |
| 管理命令 | `INFO`、`CONFIG` 与 `CLIENT` 的子集 |
| SQL 接口 | `redis.command(text[], integer)` 与 `redis.command_bin(bytea[], integer)`，可与业务表在同一事务中提交或回滚 |
| 认证 | 原生 PostgreSQL 角色模式（`AUTH` 映射为 PostgreSQL `LOGIN` 角色，由扩展入口检查权限） |
| 传输协议 | RESP2 与 RESP3；非回环监听地址强制要求 TLS |
| 持久性 | 默认开启 `synchronous_commit = on`；PostgreSQL 确认提交后网关才返回应答 |

### Beta 功能 {#beta}

以下功能随 `0.1.0` 提供，但不做兼容性承诺，后续版本可能调整其选项或边界行为：

- Streams 与消费者组（`XADD`、`XREAD`、`XREADGROUP`、`XACK`、`XCLAIM`、`XAUTOCLAIM`、`XINFO`）。
- Bitmap、HyperLogLog 与 Geo 命令。
- `DUMP`、`RESTORE` 与 `MIGRATE`。
- 客户端缓存（`CLIENT TRACKING`、`CLIENT CACHING`、`CLIENT GETREDIR`、`CLIENT TRACKINGINFO`）。
- `MONITOR`。
- Redis ACL 兼容模式（`-auth-mode redis-acl`）。

### 不支持的功能 {#unsupported}

| 领域 | 行为与影响 |
| --- | --- |
| Lua 脚本与 Functions | `EVAL`、`EVALSHA`、`FUNCTION`、`FCALL` 返回未知命令错误。默认配置依赖 Lua 的框架无法直接使用：Celery 5.6.3 / Kombu 5.6.2 在空队列启动维护中也会调用 `EVALSHA` 释放锁；Sidekiq 8.1.7 默认调度轮询使用 Lua。`redis-py` 原生锁使用 `SET NX PX` 加锁但用 `EVALSHA` 释放，不支持脚本释放路径 |
| Cluster 与 Sentinel | 未实现 `CLUSTER` 与 `SENTINEL` 命令 |
| Redis 复制协议 | 拒绝 `REPLICAOF`、`SLAVEOF`、`SYNC`、`PSYNC`。`WAIT` 固定返回 `0` 个 Redis 副本确认，不反映 PostgreSQL WAL 或备库状态；高可用请使用 PostgreSQL 复制 |
| Redis 持久化文件 | 不支持 AOF、RDB、`SAVE`、`BGSAVE`、`BGREWRITEAOF`、`WAITAOF`（`numlocal=1`）及 `DEBUG RELOAD`；备份与恢复请使用 PostgreSQL 工具 |
| 内存淘汰 | 未实现 `maxmemory` 淘汰策略 |
| 模块 | 不支持 `MODULE` 加载与卸载及 Redis 模块（`MODULE LIST` 返回空列表） |
| 多网关 | 多个网关进程连接同一个 PostgreSQL 数据库尚未验证 |
| Redis 7.4+ 新命令 | 未实现 Redis 7.2.4 之后引入的命令（如 Hash 字段过期 `HEXPIRE`） |
| 恰好一次投递 | 提交结果未知时，网关关闭连接且绝不重放。客户端或框架在断连后的默认重试（包括 RQ、Sidekiq、Celery 与 Lettuce 的默认投递重试）可能写入重复任务，应用需按业务 ID 去重 |

## 认证与数据库 {#identity}

每个 `pgredis` 网关进程连接一个 PostgreSQL 数据库，Redis `SELECT` 在该库内切换逻辑库 `0`–`15`。逻辑库共用同一组 PostgreSQL 表，不提供租户隔离；多租户隔离请使用独立的 PostgreSQL 数据库。

默认的 `native` 认证模式下，`AUTH` 与 `HELLO ... AUTH` 验证 PostgreSQL `LOGIN` 凭据，由 PostgreSQL `GRANT` 权限控制读、写与管理入口。显式启用 `redis-acl` 模式（`-auth-mode redis-acl`）时，网关认证 Redis ACL 用户并过滤命令、键模式与 Pub/Sub 频道，但网关连接的 PostgreSQL 角色仍是权限上限。

## 数据与事务 {#transactions}

RESP 网关与 SQL 函数（`redis.command`、`redis.command_bin`）调用 `pg_redis` 中同一套 C 命令处理器。每条独立 RESP 命令在一个 PostgreSQL 事务中执行，提交确认后才发送回复。

SQL 调用直接加入调用方事务（仅支持 `READ COMMITTED`），因此业务表写入、Redis 键值修改与排队通知一起提交或回滚。在 `MULTI`/`EXEC` 中，网关先在内存排队命令，收到 `EXEC` 后在单个 PostgreSQL 事务内顺序执行：

- 普通 Redis 命令错误（如 `WRONGTYPE` 或参数错误）会作为错误项写入 `EXEC` 回复数组，队列中的其余命令继续执行并提交。
- PostgreSQL 系统错误（如串行化冲突、锁超时或内存超限）会中止并回滚整个 `EXEC` 事务。

## 按数据库串行 {#serialization}

除普通 `GET` 与不带附加选项的普通 `SET` 外，所有写命令都会先获取数据库级排他锁，并一直持有到 PostgreSQL 事务提交（含 WAL 刷盘）。因此同一数据库内写不同键也会排队，总写入吞吐受存储每秒可完成的提交次数限制。普通 `GET` 与普通 `SET` 使用库级共享锁加键级锁，写不同键时不会相互串行阻塞。

该库级排他锁用于保持跨库共享对象语义，并固定阻塞唤醒、`WATCH`、通知和 `CLIENT PAUSE` 的加锁顺序。改为按键并发需要先完成完整并发审计，已排在 `0.1.0` 之后。

候选版本 `v0.1.0-rc1` 实测基线（提交 `11411411d72ab45456904cc602cefbb13b68ff25`，2026-11-08，AMD Ryzen AI MAX+ 395 上的 Linux 容器，4 CPU、2 GiB 内存、无 swap，PostgreSQL 18.6，`fdatasync` 约 0.19 ms，使用 Redis 7.2.4 的 `redis-benchmark`，50 客户端、无流水线，`SET`/`GET` 为 10,000 个随机键、128 字节值、每项 50,000 次请求，网关连接池大小 4）：

| 负载 | `synchronous_commit=on` | `synchronous_commit=off` |
| --- | --- | --- |
| `SET`（随机键） | 8,423 次/秒，p50 5.215 ms | 20,056 次/秒，p50 1.527 ms |
| `GET`（随机键） | 29,833 次/秒，p50 0.807 ms | 32,787 次/秒，p50 0.775 ms |
| `INCR`（单热键） | 2,469 次/秒，p50 19.2 ms | 6,207 次/秒，p50 7.0 ms |
| `LPUSH`（单热键，增长至 50,000 个元素） | 2,057 次/秒，p50 23.6 ms | 4,902 次/秒，p50 9.4 ms |

磁盘刷盘延迟较高时，写延迟会成倍放大：在一台 `fdatasync` 约 20 ms 的主机上，`synchronous_commit=on` 时混合负载的 p50 达到 477 ms。部署前请先用 `pg_test_fsync` 检查磁盘。

## 对象元数据与 List 编码 {#object-metadata}

从扩展 schema `0.54` 起，以下两项对象保真跟踪默认关闭，以消除读路径上的 WAL 写入与长列表追加时的整表编码重写：

- **访问热度跟踪（`pg_redis.object_heat_tracking` 默认 `off`）：**
  - 读取键不再更新 LRU/LFU 元数据；普通 `GET` 不写 WAL，在 `synchronous_commit = on` 下也不等待 WAL 刷盘。
  - `OBJECT IDLETIME` 返回明确错误，提示访问跟踪已关闭。
  - `OBJECT FREQ` 在 LFU 策略下返回相同错误，在非 LFU 策略下返回 Redis 原有的未启用 LFU 策略错误。
  - `DEBUG OBJECT` 中的 `lru` 与 `lru_seconds_idle` 仅反映键创建、替换或 `RESTORE` 时的记录值。
- **List 布局跟踪（`pg_redis.list_layout_tracking` 默认 `off`）：**
  - `LPUSH`、`RPUSH` 与 `LLEN` 使用 schema `0.54` 新增的 `redis._list_length` 长度缓存，追加耗时不随列表长度增长（`0.53` 在同一环境下单热键 `LPUSH` 仅为 64.6 次/秒）。
  - List 的 `OBJECT ENCODING` 与 `DEBUG OBJECT` 根据当前元素和 `list-max-listpack-size` 估算 `listpack` 或 `quicklist`，不模拟列表缩短后的回切滞后。
  - `MEMORY USAGE` 不计入 List 布局元数据字节。
  - 关闭该设置前已记录布局历史的 List 会在下次写入时丢弃旧布局；若之后重新开启跟踪，这些 List 的 `OBJECT ENCODING` 会返回编码历史不可用错误，需重建该键。

## 客户端缓存 {#tracking}

`CLIENT TRACKING`、`CLIENT CACHING`、`CLIENT GETREDIR` 与 `CLIENT TRACKINGINFO` 支持普通读取跟踪、`BCAST`（含 `PREFIX`）、`OPTIN`、`OPTOUT`、`NOLOOP` 与连接 ID 重定向：

- RESP3 连接在原连接或重定向的 RESP3 连接上接收失效 push；RESP2 连接通过已订阅 `__redis__:invalidate` 频道的重定向连接接收失效消息。
- 普通模式对每个失效键发送单元素键数组（即使一次 `MSET` 修改多个键也逐键分帧）；`BCAST` 按注册前缀合并键，全量失效发送单个 null 载荷。
- SQL 写入与缓存失效通知在同一个 PostgreSQL 事务中一起提交或回滚。
- `CONFIG GET/SET tracking-table-max-keys` 限制跨逻辑库的不同跟踪键数（默认 `1,000,000`）。调低上限或完成跟踪读取时，在同一事务内同步裁剪索引。若索引或接收队列超限，pgredis 会触发全量缓存失效或关闭落后的接收连接。

## 二进制数据与大小限制 {#binary}

键、值、Hash 字段、Set 成员、ZSet 成员、Stream 条目与 Pub/Sub 频道名均以 `bytea` 存储，原样保留包含 `NUL`（`\x00`）在内的任意字节。ZSet 在分数相同时按原始字节序（`memcmp`）比较成员。

单个命令参数的最大配置长度为 `512 MiB`。在提交 `715827aa0`（Linux arm64，2026-10-21，8 GiB 容器）上，默认网关与扩展内存额度下的 512 MiB 二进制值 `SET`、`GET`、`SET GET` 与 `GETSET` 已通过两种认证模式与 RESP2/RESP3 验证。

## 断连与未知结果 {#failure}

如果命令发往 PostgreSQL 后，连接在提交确认或连接池复位阶段断开、超时或报错，事务结果可能未知。网关绝不会重放结果未知的命令，而是直接关闭客户端连接或返回明确的未知结果错误。

PostgreSQL 或网关重启会终止所有活动网络会话，清空 `WATCH`、阻塞等待、Pub/Sub 订阅与客户端缓存路由。PostgreSQL 崩溃恢复只恢复已落盘的表数据与过期截止时间，不恢复瞬态网络连接。

## MIGRATE {#migration}

独立网关调用支持 `MIGRATE`（含二进制键、核心数据类型、TTL、`COPY`、`REPLACE`、`AUTH`、`AUTH2` 与 `KEYS`）：

- 扩展在一个 SQL 事务内检查权限、锁定源键并生成序列化载荷；网关建立到目标实例的 TCP 连接，依次确认 `AUTH`、`SELECT` 与 `RESTORE` 返回 `+OK` 后，才在源端删除已迁移的键并提交。
- 若目标已执行 `RESTORE`，但随后网络中断、超时或源端提交结果未知，目标端可能已存在副本而源键仍在。网关不会重放 `MIGRATE`，也不会删除目标键来补偿源端回滚。
- 在 `MULTI`/`EXEC` 或直接 SQL 中调用 `MIGRATE` 时，若所有源键均不存在则返回 `NOKEY`；只要有源键存在就返回明确的范围错误，因为远端网络写入无法随本地 PostgreSQL 事务回滚。
- 在提交 `715827aa0`（Linux arm64，2026-10-21）上，使用同一 PostgreSQL 实例内两个独立数据库的双网关 `MIGRATE` 在 8 种认证与协议组合下通过 96 个用例；共用同一个 PostgreSQL 数据库的两个网关会因库级锁等待而超时。

## MONITOR {#monitor}

`MONITOR` 通过 RESP2 或 RESP3 输出当前 PostgreSQL 数据库中进入原生处理器的命令记录：

- 观察记录仅在外层 PostgreSQL 事务提交后可见；事务回滚和保存点回滚会丢弃未提交记录。
- 记录保留完整二进制参数并转义控制字节，同时隐藏 `AUTH`、`HELLO ... AUTH` 与 `MIGRATE ... AUTH/AUTH2` 中的密码参数。
- 每个数据库维护一个上限为 `4 MiB`、`4,096` 条记录的易失环形缓冲区。若观察连接落后导致未读记录被覆盖、权限被撤销或被观察会话执行 `PREPARE TRANSACTION`，网关会关闭该 `MONITOR` 连接以提示记录不连续。`MONITOR` 不是持久审计日志。

## 测试结果与交付阶段 {#testing}

### 主要测试结果 {#test-results}

`v0.1.0-rc1`（安装包来自 `11411411d`，2026-11-08 记录）的发布回归见[状态](/docs/redis/status/#verified)页：7 客户端冒烟 338/338，核心差分全部通过，outbox 每个配置 46/46，全新安装与 `0.52` → `0.54` 升级通过，官方子集（20 个文件，native RESP2，排除范围外标签）1,090 通过、6 失败、4 个文件中途中止。

下表的完整矩阵没有在 `v0.1.0-rc1` 上运行，每项结果都绑定表中的提交、平台与日期：

| 测试套件 | 构建与平台 | 日期 | 结果 |
| --- | --- | --- | --- |
| 官方 Redis 7.2.4 服务器矩阵（39 文件 × RESP2/RESP3 = 78 配置，Redis ACL） | `715827aa0`，Linux arm64，PG 18.6 | 2026-10-21 | 2,311 通过 / 35 失败 / 48 中止 / 4 过滤（2026-10-22 在 `3d319b780` 上运行为 2,312 / 34 / 48 / 4） |
| 官方 Redis 7.2.4 外部矩阵（39 文件 × native/ACL × RESP2/RESP3 = 156 配置） | `715827aa0`，Linux arm64，PG 18.6 | 2026-10-21 | 3,936 通过 / 56 失败 / 64 中止 / 28 过滤（另有 28 个零调用配置） |
| 核心 SQL/RESP 差分套件（4 个 RESP + 2 个 SQL 配置） | `715827aa0`，Linux arm64，PG 18.6 | 2026-10-21 | RESP 每配置 5,187 例、SQL 每配置 5,151 例，全部通过 |
| 七客户端冒烟（`redis-cli`、`redis-py`、`go-redis`、`ioredis`、`Jedis`、`Lettuce`、`StackExchange.Redis`） | `715827aa0`，Linux arm64，PG 18.6 | 2026-10-21 | 每种认证模式 169 项核心检查（共 338/338 通过；`ioredis` 仅运行 RESP2） |
| 官方 `unit/tracking` 文件 | `0.53` 安装包，Linux amd64，PG 18.6 | 2026-10-29 | 54/58 通过，4 失败（2 项 Lua/Functions、1 项 `maxmemory` 淘汰、1 项受前置失败 `EVAL` 影响的计数） |
| 混合数据集 PostgreSQL 恢复（6 个 RESP/SQL 配置，48 阶段） | `e8cb31f5`，Linux amd64，Debian 13，PG 18.6 | 2026-10-30 | 跨正常重启、立即停机 WAL 恢复与逻辑恢复共 246,784 项断言全部通过 |
| TTL 与重启恢复回归（RESP2/RESP3 各 26 个期限夹具） | `0.53` 包，Linux amd64，Debian 13，PG 18.6 | 2026-10-30 | 跨 12 次数据库重启与 3 个 PG 代次共 1,729/1,729 项检查通过 |
| 事务性发件箱（`examples/outbox.sql`，native/ACL × RESP2/RESP3） | `715827aa0`，Linux arm64，PG 18.6 | 2026-10-21 | 4 个配置各 46/46 项检查通过 |
| 应用框架套件（Django/Go、RQ 2.12.0、Spring Session 4.1.1、Sidekiq 8.1.7、Celery 5.6.3） | `715827aa0`，Linux arm64，PG 18.6 | 2026-10-21 | Django/Go 核心 64/64 通过；Spring 核心 48 + 恢复 24 通过；RQ 核心 26/28 通过；Sidekiq RESP3 下 6 项通过（默认 Lua 轮询不支持）；Celery 0/4（启动时因 `EVALSHA` 退出） |
{.wide}

### 交付阶段（P0–P6） {#stages}

原定的 P0–P6 阶段仍是长期路线图；局部检查点结果与 `v0.1.0-rc1` MVP 候选版本均不代表 P0–P6 已全部完成：

| 阶段 | 范围 |
| --- | --- |
| P0 | 参考来源、命令清单、测试台账与验收合同 |
| P1 | 原生 PostgreSQL 角色身份与安全纵向切片 |
| P2 | 核心数据类型与事务 |
| P3 | 阻塞命令、Pub/Sub 与键空间事件 |
| P4 | 首个可安装实用版本与运行验证 |
| P5 | 扩展数据类型、Redis ACL 与应用框架覆盖 |
| P6 | 管理命令、对象编码、序列化、服务器行为与七客户端矩阵 |
