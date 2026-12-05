---
title: "认证与权限"
description: "PostgreSQL 角色认证、Redis ACL 模式、TLS，以及各角色需要的授权。"
weight: 30
icon: fa-solid fa-user-shield
---

`pgredis` 在 `pg_redis` C 分发器内部对每条命令执行权限核查。即便客户端绕过 Go 网关、直接在 SQL 中调用 `redis.command(...)`，C 扩展也会在访问 `redis._keyspace` 或任何类型子表之前，先验证当前 PostgreSQL 角色的能力授权或 Redis ACL 会话。

## 认证模式 {#modes}

网关通过 `-auth-mode` 参数选择 Redis 客户端的认证方式：

{.wide}
| 模式 | 启动参数 | 客户端 `AUTH` 语法 | `pg_redis` 校验的身份依据 |
| --- | --- | --- | --- |
| PostgreSQL 角色模式 | `-auth-mode native`（默认） | `AUTH <pg_role> <password>` 或 `AUTH <password>`（使用 `-default-user`） | PostgreSQL 登录角色，以及能力标记函数上的 SQL `EXECUTE` 权限 |
| Redis ACL 模式 | `-auth-mode redis-acl` | `AUTH <acl_user> <password>` 或 `AUTH <password>`（对应 `default` 用户） | 由已绑定的 PostgreSQL 服务角色代理访问 `redis._acl_user` 表中的 Redis ACL 规则 |
{.wide .expand}

在需要认证的连接完成 `AUTH` 之前，网关会将请求命令头限制为最多 10 个参数、单个 bulk 参数不超过 16,384 字节，防止未认证连接分配大内存缓冲。

## PostgreSQL 角色权限 {#permissions}

在 `native` 模式下，`CREATE EXTENSION pg_redis` 会收回 `PUBLIC` 在全部 `redis._*` 内部表与函数上的默认权限。数据库管理员通过授予 `USAGE ON SCHEMA redis`、入口函数的 `EXECUTE` 权限，以及三个由 C 分发器检查的空能力标记函数权限来分配角色能力：

- `redis._read()`：允许执行只读命令（`GET`、`HGETALL`、`LRANGE`、`XRANGE`、`SUBSCRIBE`、`WAIT` 等）
- `redis._write()`：允许执行写入命令（`SET`、`DEL`、`LPUSH`、`XADD`、`PUBLISH`、含写入的 `EXEC` 等）
- `redis._admin()`：允许执行管理命令（`FLUSHDB`、`FLUSHALL`、`CONFIG`、`SLOWLOG`、`ACL`、`DEBUG`、`MONITOR`、`MIGRATE` 等）

```sql
-- 读写业务角色（不含管理命令权限）
CREATE ROLE app_rw LOGIN PASSWORD 'replace-with-strong-password';
GRANT USAGE ON SCHEMA redis TO app_rw;
GRANT EXECUTE ON FUNCTION
  redis._authorize(), redis._abi_version(), redis._read(), redis._write(),
  redis._dispatch(bytea[], integer),
  redis._dispatch(bytea[], integer, integer),
  redis._dispatch_single(bytea[], integer, integer),
  redis._pool_reset(),
  redis.command(text[], integer),
  redis.command_bin(bytea[], integer),
  redis.blocking_begin(bytea[], bytea, integer),
  redis.blocking_begin(bytea[], bytea, integer, integer),
  redis.blocking_poll(bytea, integer),
  redis.blocking_cancel(bytea, integer),
  redis.pubsub_open(bytea, integer),
  redis.pubsub_change(bytea, bytea[]),
  redis.pubsub_poll(bytea),
  redis.pubsub_cancel(bytea)
TO app_rw;
```

创建只读角色时，从 `GRANT EXECUTE` 列表中去掉 `redis._write()`；创建运维管理员角色时，补充授予 `redis._admin()`。

## Redis ACL 模式 {#redis-acl}

启用 `-auth-mode redis-acl` 后，网关使用单一专用 PostgreSQL 服务角色连接数据库，客户端会话则依据 `redis._acl_user` 表中持久化的规则进行认证与鉴权。

{.steps}
1. ### 创建并绑定 PostgreSQL 服务角色

   创建具备分发权限的登录角色，再以扩展管理员身份将其 `regrole` 身份绑定到 `redis._acl_service`：

   ```sql
   CREATE ROLE redis_service LOGIN PASSWORD 'replace-with-service-password';
   GRANT USAGE ON SCHEMA redis TO redis_service;
   GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA redis TO redis_service;

   SELECT redis._dispatch(ARRAY['ACLSERVICE', 'redis_service', 'ON']::bytea[], 0, 0);
   ```

   角色绑定到 `redis._acl_service` 后，若未携带有效的 `redis._acl_session` 令牌，将无法直接执行 Redis 命令。

2. ### 配置 ACL 用户与密码

   可通过 SQL 或管理员 Redis 连接配置 ACL 用户：

   ```sql
   SELECT redis.command(ARRAY[
     'ACL', 'SETUSER', 'alice',
     'on', '>alice-secret',
     '~app:*', '&events:*',
     '+@read', '+@write', '-@admin'
   ]);
   ```

   支持的 `ACL` 子命令包括 `SETUSER`、`DELUSER`、`GETUSER`、`LIST`、`USERS`、`WHOAMI`、`CAT`、`GENPASS`、`DRYRUN`、`LOG`、`LOAD` 与 `SAVE`（因 ACL 规则直接持久化在 PostgreSQL WAL 中而非外部 `aclfile`，`LOAD` 与 `SAVE` 会报告未配置外部 ACL 文件）。

3. ### 以 `redis-acl` 模式启动网关

   请勿在 `-pg` 端点中写入密码；通过 `-acl-service-user` 与 `-acl-service-password-file`（或环境变量 `PGREDIS_ACL_SERVICE_PASSWORD`）提供服务角色凭据：

   ```bash
   pgredis \
     -listen 127.0.0.1:6379 \
     -auth-mode redis-acl \
     -acl-service-user redis_service \
     -acl-service-password-file /etc/pgredis/service.pass \
     -pg "postgres://127.0.0.1:5432/postgres?sslmode=disable"
   ```

`CONFIG SET requirepass` 仅更新 `redis._acl_config` 中 Redis `default` 用户的密码，不会修改 PostgreSQL `LOGIN` 角色密码。`CONFIG SET acl-pubsub-default` 控制新建 ACL 用户与 `RESET` 时的默认 Pub/Sub 频道策略（默认为 `resetchannels`，可设为 `allchannels`）。`redis._acl_user`、`redis._acl_config` 与 `redis._acl_service` 已注册到 `pg_extension_config_dump`，因此 `pg_dump` 与 `pg_restore` 可跨集群保留 ACL 用户与服务角色绑定。

## 传输加密与多租户隔离 {#isolation}

- **远程监听强制 TLS：** 当 `-listen` 绑定非回环地址（如 `0.0.0.0`、`::` 或局域网 IP）时，必须同时指定 `-tls-cert` 与 `-tls-key`（最低 TLS 1.2）；未启用 TLS 时网关会立即拒绝启动。
- **数据库链路加密：** 切勿在 `-pg` 端点 URL 中嵌入密码。当网关与 PostgreSQL 跨主机通信时，应在 `-pg` 连接串中配置 `sslmode=verify-full`。
- **多租户隔离：** 同一 PostgreSQL 数据库内的 16 个逻辑 Redis 数据库（`SELECT 0` 至 `SELECT 15`）共享同一张 `redis._keyspace` 表、Pub/Sub 事件队列与 `MONITOR` 环形缓冲区。隔离不同租户时，应使用独立的 PostgreSQL 数据库并运行独立的 `pgredis` 网关实例。
