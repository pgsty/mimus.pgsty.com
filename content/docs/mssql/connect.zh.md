---
title: "首次 TDS 连接"
description: "用 FreeTDS 登录并写入两行，从 PostgreSQL 核对结果，再配置和核验 TLS。"
weight: 20
---

## 登录并写入两行 {#first-login}

完成[初始化](/zh/docs/mssql/install/#initialize)后，在本机客户端 shell 执行以下命令。FreeTDS 的 `tsql` 会提示输入 `bbf_admin` 的口令。`-H` 和 `-p` 指定 TCP 地址和端口，`-D master` 选择登录后的**逻辑数据库**。出现 `1>` 提示符即可输入新的批次。

```sh
TDSVER=7.4 tsql -H 127.0.0.1 -p 1433 -U bbf_admin -D master
```

在新建的示例库中，于 `tsql` 提示符输入以下内容。另起一行的 `GO` 将批次发给服务器，`exit` 返回 shell。预期先看到 `master`，再看到 `n = 2`、`total = 42`。这里选 `master` 是为了初始化后即可验证。正式业务表应放在应用逻辑库中。

```sql
SELECT DB_NAME() AS current_db;
GO
CREATE TABLE dbo.mimus_probe (id int PRIMARY KEY, amount int NOT NULL);
GO
INSERT INTO dbo.mimus_probe VALUES (1, 40), (2, 2);
SELECT COUNT(*) AS n, SUM(amount) AS total FROM dbo.mimus_probe;
GO
exit
```

回到操作系统用户 `postgres` 的原 shell，用原生 `psql` 核对，预期为 `wire | 2 | 42`。TDS 会话写入的是逻辑库 `master` 中的 `dbo`，PostgreSQL 从物理模式 `master_dbo` 读取这张表。

```sh
psql -X -d wire -c 'SELECT current_database(), count(*), sum(amount) FROM master_dbo.mimus_probe;'
```

## 地址、认证与客户端参数 {#parameters}

| 参数 | 本版行为 |
| --- | --- |
| 监听地址和端口 | TDS 绑定地址时读取 PostgreSQL 的 `listen_addresses`。虽然扩展注册了 `babelfishpg_tds.listen_addresses`，单设它无法限制监听地址。`babelfishpg_tds.port` 默认 1433。变更绑定需重启。 |
| 库名、用户 | HBA 按**物理库** `babelfishpg_tsql.database_name`、来源地址和登录名匹配。驱动发送**逻辑库**名（JDBC 为 `databaseName`）。HBA 采用第一条匹配规则，修改后重载并重连。使用主机名时兼顾 IPv4 和 IPv6。 |
| 口令登录 | `password`、`md5` 两种 HBA 方法均取 LOGIN7 中的口令，与 PG 角色保存的校验值比对，也能校验 SCRAM 格式的口令。TDS 拒绝 `scram-sha-256` **HBA 方法**。`trust` 跳过校验。跨网络传口令应使用 TLS。 |
| 集成认证 | `gss` 路径要求构建启用 GSS，并配好 Kerberos 凭据。TDS 拒绝 NTLMSSP，也不支持 HBA 的 SSPI、peer、ident、LDAP、PAM、BSD 和证书登录。OAuth 登录会返回认证错误。本次实际使用口令登录。 |
| 协议版本与包长 | `babelfishpg_tds.tds_default_protocol_version = DEFAULT` 时跟随客户端，可配置的版本最高到 TDS 7.4，本例使用 7.4。默认包长 4096 字节，客户端指定非零包长时须在 512–32767 字节之间，实际向下取 4 的倍数。服务器对 MARS 选项返回零，同时保持多组活动结果时请分用不同连接。 |

[上游 TDS 监听实现](https://github.com/babelfish-for-postgresql/babelfish_extensions/blob/a6e79da1b28c72e4801abbc9b58f946c10fcb6f9/contrib/babelfishpg_tds/src/backend/tds/support_funcs.c) · [登录与 PRELOGIN 处理](https://github.com/babelfish-for-postgresql/babelfish_extensions/blob/a6e79da1b28c72e4801abbc9b58f946c10fcb6f9/contrib/babelfishpg_tds/src/backend/tds/tdslogin.c) · [TDS 参数](https://github.com/babelfish-for-postgresql/babelfish_extensions/blob/a6e79da1b28c72e4801abbc9b58f946c10fcb6f9/contrib/babelfishpg_tds/src/backend/tds/guc.c)

## 在真实会话核验 TLS {#tls}

使用启用了 OpenSSL 的 Mimus。服务端由操作系统属主安装服务器证书与私钥，让 PostgreSQL 可读，并按 PostgreSQL 要求设置私钥权限。证书应覆盖客户端实际使用的主机名，本例是 `localhost`。在 `postgresql.conf` 中设置以下参数。

```ini
ssl = on
ssl_cert_file = 'server.crt'
ssl_key_file = 'server.key'
babelfishpg_tds.tds_ssl_min_protocol_version = 'TLSv1.2'
babelfishpg_tds.tds_ssl_max_protocol_version = 'TLSv1.2'
babelfishpg_tds.tds_ssl_encrypt = on
```

TDS 的协议下限、上限默认分别为 `TLSv1`、`TLSv1.2`，可选项未包含 TLS 1.3。TLS 和加密参数允许重载，但扩展在服务器启动时建立 TLS 上下文。配置证书、私钥或版本范围后应重启并新建连接。服务器已加载 SSL 时，`tds_ssl_encrypt = on` 使 PRELOGIN 要求整个会话加密。默认 `off` 时，取决于客户端请求与能力，可能全程加密、仅登录加密或全程明文。只打开该开关不能弥补 TLS 上下文缺失。

对本例仅监听 IPv4 的端点，将练习中的 HBA 记录换为 `hostssl wire bbf_admin 127.0.0.1/32 password`。用于远程时限定实际客户端地址和服务监听接口，并排除该登录名回退到明文的规则。在客户端 `freetds.conf` 添加以下配置，并把 CA 路径替换为实际签发 CA 的文件路径。

```ini
[mimus-tls]
host = localhost
port = 1433
tds version = 7.4
encryption = require
ca file = /path/to/root.crt
check certificate hostname = yes
```

以 `bbf_admin` 登录。本例服务器绑定 `127.0.0.1`，客户端通过 `localhost` 连接，并用这个主机名校验证书。

```sh
tsql -S mimus-tls -U bbf_admin -D master
```

在 `tsql` 提示符执行以下查询，FreeTDS 1.5.18 实测返回 `1 | TLSv1.2`。Microsoft JDBC 全程加密并校验证书的对应选项是 `encrypt=true`、`trustServerCertificate=false`，客户端需信任签发 CA，连接主机名须匹配证书。JDBC 批量写入实测另用了回环连接配置。

```sql
SELECT ssl, version FROM pg_stat_ssl WHERE pid = @@SPID;
GO
```
