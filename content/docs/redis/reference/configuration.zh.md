---
title: "配置"
description: "网关参数与 pg_redis 设置及其默认值。"
weight: 70
icon: fa-solid fa-sliders
---

`pgredis` 的配置分为两部分：`pgredis` Go 网关可执行文件的命令行参数（定义于 `cmd/pgredis/main.go`），以及由 PostgreSQL 与 `pg_redis` 扩展管理的数据库级设置（对应 `v0.1.0-rc1`、schema `0.54`、提交 `11411411d72ab45456904cc602cefbb13b68ff25`）。

## 网关命令行参数 {#flags}

{.wide}
| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `-listen` | `127.0.0.1:56379` | RESP 监听地址（Mimus 标准部署规划端口为 `6379`）。 |
| `-pg` | `postgres://127.0.0.1:55432/pgredis?sslmode=disable` | 不含密码凭据的 PostgreSQL 连接串。 |
| `-auth-mode` | `native` | 认证模式：`native`（PostgreSQL 角色）或 `redis-acl`（`redis._acl_user`）。 |
| `-acl-service-user` | `空` | 启用 `-auth-mode redis-acl` 时使用的已绑定 PostgreSQL `LOGIN` 角色。 |
| `-acl-service-password-file` | `空` | ACL 服务角色密码文件路径（仅去除末尾一个换行符）；未指定时读取环境变量 `PGREDIS_ACL_SERVICE_PASSWORD`。 |
| `-default-user` | `app` | `native` 模式下单参数 `AUTH <password>` 默认使用的 PostgreSQL `LOGIN` 角色。 |
| `-client-default-resp` | `2` | 新建连接及 `RESET` 后的初始线协议版本（仅接受 `2` 或 `3`）。 |
| `-max-clients` | `1024` | 最大并发 RESP 客户端连接数。 |
| `-max-pools` | `8` | 缓存的 PostgreSQL 身份连接池数量上限。 |
| `-pool-size` | `4` | 每个身份连接池的最大 PostgreSQL 后端连接数（`1..2147483647`）。 |
| `-tls-cert` | `空` | RESP 服务端 TLS 证书路径（非回环地址监听时必填）。 |
| `-tls-key` | `空` | RESP 服务端 TLS 私钥路径（非回环地址监听时必填）。 |
| `-max-bulk-bytes` | `536870912`（`512 MiB`） | 单个请求 bulk 参数的最大字节数。 |
| `-max-frame-bytes` | `1074790400`（`1 GiB + 1 MiB`） | 单条请求帧内所有参数字节数的总和上限。 |
| `-max-reply-bytes` | `1074790400`（`1 GiB + 1 MiB`） | 完整回复（含 `EXEC` 子回复）的最大线协议字节数。 |
| `-max-input-bytes` | `2147483648`（`2 GiB`） | 跨连接共享的实时输入载荷与记账内存预算。 |
| `-max-output-bytes` | `2147483648`（`2 GiB`） | 跨连接共享的实时回复、工作区与记账内存预算。 |
| `-max-pg-read-bytes` | `2147483648`（`2 GiB`） | 跨连接共享的 PostgreSQL 接收缓冲与 `DataRow` 元数据预算。 |
| `-max-pg-message-bytes` | `1073741822`（`1 GiB - 2 B`） | 单个 PostgreSQL 线协议消息体的最大字节数。 |
| `-frame-read-timeout` | `30s` | 从收到帧首字节起算的完整请求帧读取超时。 |
| `-command-timeout` | `30s` | 单条命令在 PostgreSQL 侧的执行超时。 |
| `-write-timeout` | `10s` | 向客户端套接字写出回复帧的超时时间。 |
| `-tls-handshake-timeout` | `5s` | 客户端 TLS 握手超时时间。 |
| `-version` | `false` | 打印产品版本（如 `pgredis 0.1.0`）并退出。 |
{.wide .expand}

`-pg` 端点不得包含密码。在 `native` 模式下，客户端通过 `AUTH` 或 `HELLO ... AUTH` 提交其 PostgreSQL 角色凭据；在 `redis-acl` 模式下，网关使用 `-acl-service-user` 连接数据库，并由扩展核验 `redis._acl_user` 中的用户密码哈希。

## 连接池与默认协议 {#pools}

- **按身份隔离的连接池：** 网关按目标数据库与已认证身份隔离连接池（`-max-pools 8`、`-pool-size 4`）。存在活跃引用的连接池不会被淘汰，并额外保留 4 条用于临时凭据验证的连接额度。后端连接只有在完整完成事务清理与会话复位（`redis._pool_reset()`）后才会归还池中；任何状态不确定的连接都会立即关闭。
- **默认 RESP 版本：** `-client-default-resp 3` 可使新连接默认进入 RESP3 模式。客户端可通过 `HELLO 2` 或 `HELLO 3` 切换当前连接协议，`AUTH` 保持当前协议不变，`RESET` 则恢复为网关启动时 `-client-default-resp` 指定的默认版本。

## PostgreSQL 扩展 GUC 设置 {#extension}

以下 PostgreSQL GUC 参数可在 `postgresql.conf` 中配置（或由超级用户通过 `ALTER DATABASE ... SET` 按库设置）：

{.wide}
| GUC 名称 | 默认值 | 生效级别 | 说明 |
| --- | --- | --- | --- |
| `pg_redis.maintenance_database` | `'postgres'` | `postmaster`（需 `shared_preload_libraries`） | 后台维护 worker 执行过期键删除与会话租约回收的目标数据库。 |
| `pg_redis.maintenance_role` | `'postgres'` | `postmaster`（需 `shared_preload_libraries`） | 后台维护 worker 连接数据库所使用的 PostgreSQL 角色。 |
| `pg_redis.object_heat_tracking` | `off` | `superuser` | 设为 `on` 时，每次访问键都会更新 `redis._object_heat` 中的 LRU/LFU 元数据，使 `OBJECT IDLETIME` 与 `OBJECT FREQ` 返回实时统计（此时只读查询也会产生 WAL）。 |
| `pg_redis.list_layout_tracking` | `off` | `superuser` | 设为 `on` 时，开启期间新建的列表会在每次写入时维护精确的 listpack/quicklist 编码转换状态。 |
{.wide .expand}

## Redis `CONFIG GET` 与 `CONFIG SET` {#redis-config}

`pg_redis` 将受支持的 Redis 运行时配置持久化在 PostgreSQL 表中，使其遵循 SQL 事务、保存点回滚与 `pg_dump` 逻辑备份：

{.wide}
| 配置项 | 默认值 | 底层存储表 | 作用 |
| --- | --- | --- | --- |
| `notify-keyspace-events` | `""`（关闭） | `redis._config` | 启用键空间（`K`）与键事件（`E`）Pub/Sub 通知。 |
| `slowlog-log-slower-than` | `10000`（10 ms） | `redis._slowlog_config` | 记录到 `redis._slowlog` 的慢日志微秒阈值（负数表示关闭）。 |
| `slowlog-max-len` | `128` | `redis._slowlog_config` | 慢日志表保留的最大记录条数。 |
| `latency-tracking-info-percentiles` | `"50 99 99.9"` | `redis._slowlog_config` | `INFO latencystats` 输出的延迟分位数列表。 |
| `acllog-max-len` | `128` | `redis._acl_config` | `redis._acl_log`（`ACL LOG`）保留的最大事件条数。 |
| `requirepass` | `""` | `redis._acl_config` | Redis `default` ACL 用户的密码（不会修改 PostgreSQL `LOGIN` 角色密码）。 |
| `acl-pubsub-default` | `"resetchannels"` | `redis._acl_config` | 新建 ACL 用户与执行 `RESET` 时的默认 Pub/Sub 频道权限策略（`resetchannels` 或 `allchannels`）。 |
| `tracking-table-max-keys` | `1000000` | `redis._tracking_config` | `redis._tracking_key` 跟踪键数量上限，超出时淘汰早期条目并发送失效通知。 |
| `client-output-buffer-limit` | `"normal 0 0 0 slave 268435456 67108864 60 pubsub 33554432 8388608 60"` | `redis._output_config` | 按连接类别设置的 `<硬限额> <软限额> <持续秒数>` 输出缓冲限制（接受 `replica` 作为 `slave` 别名）。 |
| `hash-max-listpack-entries`、`hash-max-listpack-value`、`list-max-listpack-size`、`list-compress-depth`、`set-max-intset-entries`、`set-max-listpack-entries`、`set-max-listpack-value`、`zset-max-listpack-entries`、`zset-max-listpack-value`、`stream-node-max-bytes`、`stream-node-max-entries` | Redis 7.2.4 默认值 | `redis._config` | 控制 `OBJECT ENCODING` 报告阈值与 `XTRIM` 近似裁剪的内部节点边界。 |
{.wide .expand}

## 客户端输出缓冲限制与路由日志 {#client-output}

- **`client-output-buffer-limit` 计量规则：** `normal` 类别适用于普通命令连接、`MONITOR` 连接与仅开启客户端缓存跟踪的连接（默认为 `0 0 0` 不限制）；`pubsub` 类别适用于含有订阅的连接（默认硬限额 `32 MiB`、软限额 `8 MiB` 持续 `60` 秒）。计费涵盖网关保留的 Go 回复字节数以及所属 `redis._pubsub_event` 队列或 `MONITOR` 环中的未读输出。一旦触发硬限额或持续超时软限额，网关直接关闭连接，不再追加错误回复帧。
- **服务端路由失败日志：** 当 Pub/Sub 或 Tracking 路由因容量、消息条数、单条消息大小或身份权限检查失败时，`pg_redis` 会向 PostgreSQL 服务端日志写入 `pg_redis Pub/Sub route failure decision`，记录失败原因、数据库 OID、事务 XID 与新元组位置，且不包含会话令牌、频道名或业务消息体。
