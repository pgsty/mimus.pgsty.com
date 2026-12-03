---
title: "口令认证与 TLS"
description: "匹配 HBA 规则，认证已有 PostgreSQL 角色并从 MySQL 连接验证 TLS。"
weight: 10
---

## 口令认证 {#plugins}

使用具备 `LOGIN` 且对目标 PostgreSQL 数据库有 `CONNECT` 权限的角色登录。`pg_hba.conf` 按目标库、角色、传输方式与客户端地址匹配，第一条匹配规则生效；选择 MySQL schema 及检查其权限发生在后。该监听器处理 `reject`、`trust`、`password`、`md5`、`scram-sha-256` 与 `cert`；其他 HBA 认证方式会返回不支持错误。[PostgreSQL HBA 匹配规则](https://www.postgresql.org/docs/19/auth-pg-hba-conf.html)

### 完整认证与缓存认证 {#caching-sha2}

MariaDB CLI 11.8.9 通过 TLS 连接时，命中 `trust` 规则的无口令登录可以成功。在同一条规则下提供口令会收到错误 1047。需要用口令登录时，使用匹配的 `scram-sha-256` HBA 规则。

默认插件在缓存未命中时走完整认证：TLS 内传递口令，或在非 TLS 连接上通过 RSA-OAEP 交换口令。服务端使用角色的 PostgreSQL 验证器核对口令。`scram-sha-256` HBA 规则要求角色持有 SCRAM 验证器。之后的连接可走快速质询应答；角色改密后旧缓存失效。RSA 仅保护口令交换，保护查询和结果集需要 TLS。旧客户端若要求 `mysql_clear_password`，应在 HBA 中强制 TLS，并在客户端启用该插件。

### 要求并验证 TLS {#hba-tls}

在支持 OpenSSL 的内核上设置 `ssl=on` 并提供服务端证书和私钥（`ssl_cert_file`、`ssl_key_file`）。证书须包含客户端使用的主机名或 IP。将下面的规则放在较宽泛的 host 规则前，并将 CIDR 替换成应用实际网段。这两条规则对使用两种 TCP 协议进入该 PostgreSQL 库的指定角色均生效。编辑后重载 HBA。

```text
hostssl   postgres  app_user  192.0.2.0/24  scram-sha-256
hostnossl postgres  app_user  192.0.2.0/24  reject
```

Oracle MySQL 客户端使用 `--ssl-mode=VERIFY_IDENTITY --ssl-ca=ca.pem`，MariaDB 客户端使用 `--ssl-verify-server-cert --ssl-ca=ca.pem`。连接证书对应的主机，在 MySQL 客户端中查询本后端的 TLS 状态。

```sql
SELECT ssl, version, cipher FROM pg_stat_ssl WHERE pid = pg_backend_pid();
```
