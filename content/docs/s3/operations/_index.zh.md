---
title: "运维"
description: "安装、高可用运行、备份、升级、监控与排障。"
weight: 60
icon: fa-solid fa-gears
---

`pgsilo` 网关提供 S3 接口、Web Console 与授权评估，PostgreSQL 负责持久化全部对象、分段数据与控制面状态。日常运维需同时关注网关层与数据库层：网关进程存活不代表 PostgreSQL 当前可写，桶逻辑用量也不等于数据库物理磁盘占用。

## 运维指南目录 {#guides}

| 运维任务 | 指南页面 |
| --- | --- |
| 准备 PostgreSQL 数据库并在 Linux 或 macOS 上部署网关 | [安装](/docs/s3/operations/install/) |
| 水平扩展无状态写网关、挂载只读物理备库与执行故障切换 | [高可用](/docs/s3/operations/ha/) |
| 备份并恢复 PostgreSQL 集群、WAL 流与外部加密密钥 | [备份与恢复](/docs/s3/operations/backup/) |
| 执行协调停写、schema 迁移与网关版本升级 | [升级](/docs/s3/operations/upgrade/) |
| 配置读写健康探针、采集 `/minio/metrics/v3/pg` 指标与容量规划 | [监控](/docs/s3/operations/monitoring/) |
| 排查 TLS 证书、连接池满（HTTP 503 / 429）、IAM 租约与空间增长 | [排障](/docs/s3/operations/troubleshooting/) |
| 使用尚未公开发布的 Pigsty 角色分支批量部署网关 | [用 Pigsty 部署](/docs/s3/operations/pigsty/) |
{.wide}

## 日常运行准则 {#operating-rules}

- 同一部署内的所有网关必须连接同一逻辑 PostgreSQL 数据库（或其物理备库），并保持一致的根凭据、有效地区、静态 SSE-S3 密钥、`SILO_PG_SEGMENT_SIZE` 与 `SILO_PG_MAX_OBJECT_SIZE`。
- 网关以可信普通数据库所有者（`silo_owner`）连接数据库；业务应用使用独立的 SQL 登录角色（如 `app_sql`），仅访问 `silo_api` 与 `silo_bucket`，严禁直接访问私有 `silo` schema。
- 即使业务仅通过 SQL 调用 `silo_api`，也必须至少保留一个连接主库的可写 `silo server` 网关进程，以驱动生命周期过期清理、孤立注解回收以及备库授权所需的心跳写入。
- 在备份恢复与故障切换时，按事务边界核对数据一致性：同一 SQL 事务内的业务表行与 `silo_api` 对象操作共同提交、共同恢复；而独立的 S3 HTTP 请求各自作为独立事务提交。
