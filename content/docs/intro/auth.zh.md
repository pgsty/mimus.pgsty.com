---
title: 认证与角色
description: 各协议目前如何认证，以及把它们映射到 PostgreSQL 角色时待决定的问题。
weight: 35
icon: fa-solid fa-key
---

> [!WARNING] 尚未设计
> Mimus 还没有统一认证设计。本页记录各来源项目目前的认证方式，以及设计需要决定的事项。这些方式都还没有放在一起测过。

## 各协议目前的做法 {#today}

| 协议 | 凭据 | 校验依据 | 说明 |
| --- | --- | --- | --- |
| PostgreSQL | SCRAM-SHA-256、MD5、证书 | `pg_hba.conf`、`pg_authid` | 原生 |
| MySQL | TLS 或 RSA 下的 `caching_sha2_password`；按需使用 `mysql_clear_password` | PostgreSQL 的 SCRAM 或 MD5 凭据与 `pg_hba.conf` | 同一个密码两种协议通用 |
| SQL Server（TDS） | SQL Server 登录名 | Babelfish 创建的 PostgreSQL 角色 | 需要 `md5` HBA 规则，`scram-sha-256` 规则会被拒绝 |
| Redis | `AUTH` / `HELLO AUTH` | PostgreSQL LOGIN 角色与密码（默认 `native` 模式） | 命令权限由 `redis._read()`、`_write()`、`_admin()` 控制；Redis ACL 模式为 Beta |
| etcd | 客户端证书（mTLS） | 精确匹配 URI SAN，通常是 `spiffe://pgetcd/tenant/<t>` | 每个租户一个网关进程、一个库、一个角色；不支持 etcd Auth RPC |
| S3 | SigV4 访问密钥、STS | 存在 PostgreSQL 里的 S3 IAM | 可选的 `iam_and_pg` 模式还要求绑定的 PostgreSQL 角色具备权限 |

## 设计需要回答的问题 {#questions}

- **一个身份还是多个**：是否每个协议的用户都是一个 PostgreSQL 角色；etcd 租户、S3 访问密钥与角色是什么关系。
- **策略放在哪里**：`pg_hba.conf` 覆盖会话型协议，网关则自己校验凭据；设计要说明二者共享哪些规则。
- **密码格式**：TDS 需要 MD5，而 PostgreSQL 其余部分更倾向 SCRAM。同一个集群混用两者有安全代价。
- **吊销**：角色被吊销或密码轮换后，如何传到已打开的网关会话；目前要到下一次检查时才生效。
- **审计**：请求经过网关的池化连接到达时，如何归属到具体的人。
