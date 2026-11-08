---
title: "认证"
description: "TLS 或 RSA 下的 caching_sha2_password、mysql_clear_password，以及它们如何使用 PostgreSQL 凭据。"
weight: 20
icon: fa-solid fa-key
---

OpenHalo 18 对照 PostgreSQL 的 `pg_hba.conf` 规则与 `pg_authid` 中存储的角色凭据完成 MySQL 连接认证。无论通过 `CREATE ROLE ... PASSWORD`、`ALTER ROLE ... PASSWORD`，还是通过 MySQL 的 `CREATE USER ... IDENTIFIED BY` / `ALTER USER` 设置口令，同一个密码均可同时用于 5432 端口和 3306 端口。

## 支持的认证插件 {#plugins}

`aux_mysql` 在初始握手包中通告 `mysql.default_authentication_plugin` 指定的插件（默认为 `caching_sha2_password`）：

| 插件 | 报文交换方式 | 适用场景 |
| --- | --- | --- |
| `caching_sha2_password` | 握手包下发 20 字节随机挑战值；快速路径使用共享内存中的 `SHA256(SHA256(pw))` 缓存校验；完整路径通过 TLS 发送口令，或使用服务端 RSA 公钥（RSA-OAEP）加密口令 | MySQL 8.0+ 及现代 5.7/8.x 驱动（Connector/J、`go-sql-driver`、`PyMySQL`、`mysql` / MariaDB CLI）的默认方式。完整认证需启用 OpenSSL。 |
| `mysql_clear_password` | 客户端发送以 `\0` 结尾的明文口令包；服务端对照 `pg_authid` 校验 | 不支持 `caching_sha2_password` RSA 交换的旧客户端，或未带 `--with-openssl` 编译的构建。建议仅在 TLS 或本机回环上使用。 |
{.fields}

openHalo 1.0 使用 `mysql_native_password`，而 OpenHalo 18 默认改为 `caching_sha2_password`。原因是 PostgreSQL 在 `pg_authid.rolpassword` 中存储的是 `SCRAM-SHA-256` 或 `MD5` 校验值，服务端在不接触一次原始口令的前提下无法直接推导出 `SHA1(SHA1(password))` 或 `SHA256(SHA256(password))`。

## `caching_sha2_password` 的工作流程 {#caching-sha2}

`caching_sha2_password` 实现与 MySQL 8 相同的双路径状态机：

1. **快速认证路径（`0x03` Perform Fast Authentication）**：
   - 客户端在握手响应中发送 `XOR(SHA256(pw), SHA256(SHA256(SHA256(pw)) || nonce))`。
   - 服务端在共享内存缓存（`mysql.auth_cache_size`，默认 `1024` 条）中查找该用户。每条缓存记录保存二阶摘要 `SHA256(SHA256(pw))` 以及当前 `pg_authid.rolpassword` 的 `SHA256` 摘要。
   - 若缓存命中且 `rolpassword` 摘要与当前 `pg_authid` 一致，服务端以常量时间比对挑战响应，验证通过后返回 `AuthMoreData(0x03)` 与 `OK` 包。
2. **完整认证路径（`0x04` Perform Full Authentication）**：
   - 实例启动后某用户首次登录、通过 `ALTER ROLE ... PASSWORD` 修改了密码、或将 `mysql.auth_cache_size` 设为 `0` 时，缓存未命中，服务端返回 `AuthMoreData(0x04)`。
   - **TLS 连接**：若客户端在握手阶段已升级为 TLS，客户端直接在加密通道内发送口令。
   - **非加密 TCP 连接（RSA-OAEP）**：客户端发送 `0x02` 请求服务端 RSA 公钥；服务端从 `mysql.rsa_private_key_file`（默认 `$PGDATA/mysql_rsa_private_key.pem`，首次启动不存在时自动生成 2048 位密钥对）导出并返回 PEM 公钥；客户端将口令与 20 字节握手随机数异或后使用 RSA-OAEP 加密发回。
   - 服务端解密得到口令，对照 `pg_authid` 中的 PostgreSQL `SCRAM-SHA-256` 或 `MD5` 凭据完成校验；校验通过后，将 `SHA256(SHA256(pw))` 与 `SHA256(rolpassword)` 写入共享内存缓存，供后续连接走快速认证。

> [!NOTE]
> 由于每条缓存都绑定了 `SHA256(pg_authid.rolpassword)`，无论从 PostgreSQL 一侧执行 `ALTER ROLE ... PASSWORD`，还是从 MySQL 一侧执行 `ALTER USER ... IDENTIFIED BY`，都会立即使旧缓存条目失效，无需手工执行 `FLUSH PRIVILEGES` 或额外挂载密码钩子。

## 与 `pg_hba.conf` 及 TLS 的配合 {#hba-tls}

`aux_mysql` 在内核钩子的 `authenticate` 阶段读取并执行 `pg_hba.conf`：

- `pg_hba.conf` 中的 **`trust`**、**`reject`** 以及 **`scram-sha-256` / `md5` / `password`** 规则按客户端源 IP、目标数据库（`mysql.database`）和用户名同样作用于 MySQL 连接。
- **`hostssl`** 规则要求 MySQL 客户端在握手阶段先完成 TLS 升级，未加密连接会被直接拒绝。
- 3306 端口上的 TLS 直接调用 PostgreSQL 的 `secure_open_server()`，共用 `ssl_cert_file`、`ssl_key_file` 和 `ssl_ca_file` 配置，并在 `pg_stat_ssl` 视图中可观测。
