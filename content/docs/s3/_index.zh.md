---
title: S3
description: "通过 Silo 的 PostgreSQL 后端 pgsilo 提供 S3 对象存储与 SQL 接口。"
weight: 80
icon: fa-solid fa-bucket
sidebar_root_for: self
menus:
  main:
    identifier: docs-s3
    parent: docs
    weight: 80
    params:
      icon: fa-solid fa-bucket
cascade:
  theme_color: '#a8480b'
  theme_color_dark: '#f0a46c'
---

S3 客户端与 SDK 访问 **Silo**，即 PGSTY 维护的 MinIO 服务端分支，它保留了 S3、SigV4、IAM 与控制台前端。
换上 **pgsilo** 后端后，Silo 把一切都存进 PostgreSQL：对象内容、元数据、版本、分片上传状态、桶配置和 IAM。
网关是无状态的；SQL 接口可以在 PostgreSQL 事务里读写同样的对象。

| 项目 | 说明 |
| --- | --- |
| 状态 | **MVP 开发中。**目标是作为实验性后端随 Silo 正式版本发布，不单独发布 pgsilo 二进制。schema 版本 14。目前没有任何公开发布。 |
| 端口 | S3 与 STS 在 9000；控制台在 9001 |
| 网关 | Silo 服务端（Go）加 PostgreSQL `ObjectLayer`；用 `SILO_PG_DSN` 代替磁盘路径启动 |
| 数据库 | schema `silo`（私有）、`silo_api`（11 个公开函数）、`silo_bucket`（每个桶一个 ACL 关系）；PostgreSQL 16 及以上 |
| 内核补丁 | 不需要；可在原生 PostgreSQL 上运行 |
| 许可证 | Silo 服务端：AGPL-3.0-or-later |
{.fields}

## S3 如何映射到 PostgreSQL {#mapping}

- **对象内容**以 `bytea` 分段存储，默认每段 8 MiB。对象默认上限 256 MiB，初始化时可设为最大 1 GiB。
- **元数据、版本、删除标记与分片上传**都是表中的行，所以一次写入要么完整提交，要么完全不生效。
- **IAM** 用户、组、策略和服务账号存在数据库里，缓存的 IAM 状态有 5 秒租约。
- **SQL 接口**：`silo_api.put_object`、`get_object`、`list_objects` 等 11 个函数可在调用方的事务里使用
  （Read Committed），以 `session_user` 识别调用者。

## 试一试 {#try}

```sql
BEGIN;
SELECT * FROM silo_api.put_object('attachments', 'invoice/2026-001.txt',
                                  convert_to('paid', 'UTF8'), 'text/plain');
COMMIT;
```

提交之后，就能通过 S3 以 `attachments/invoice/2026-001.txt` 读到这个对象。

## 限制 {#limits}

- 每个网关默认使用 32 个 PostgreSQL 连接。当前候选版本（`1d387725c`）在并发请求超过 32 个时会排队最多 5 秒，超时后返回 HTTP 503 `SlowDown`。
- 不支持事务池模式的 PgBouncer。
- SQL 事务、原生授权、STS、生命周期、对象锁定、配额、注解与 ZIP 解压、备用网关都是预览功能。
- 不支持：SSE-KMS 或外部 KMS、复制、分层存储、纠删码、自动高可用。

## 替代方案 {#alternatives}

[`pgs3`](https://github.com/pgsty/pgs3) 在 PostgreSQL 后台进程里直接提供路径风格的 S3 服务。它是早期 alpha
（v0.1.1），没有 TLS、IAM 和生命周期。Mimus 会在两者中选一个作为默认的 S3 实现。

## 来源与署名 {#source}

pgsilo 由 PGSTY 与 Silo 贡献者开发；Silo 的通用文档见 [silo.pgsty.com](https://silo.pgsty.com/)。
Silo 派生自 MinIO 项目，© 2015–2025 MinIO, Inc.。Silo 与 Mimus 均与 MinIO, Inc. 无关联，也未获其认可。
`MINIO_*` 变量与 `/minio/` 路径只为兼容而保留。

本栏目的页面改编自 pgsilo 配套文档，© PGSTY & SILO Contributors，CC BY 4.0；见[许可与署名](/about/license/#adapted)。
