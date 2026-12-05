---
title: 技术参考概览
linkTitle: 参考概览
description: pg_tde 的使用参考、SQL 函数、GUC 参数和流复制配置入口。
type: docs
translation_notice: en
upstream_link: https://github.com/percona/pg_tde/blob/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a/documentation/docs/advanced-topics/tech-reference.md
upstream_name: percona/pg_tde documentation
upstream_copyright: 版权所有 © 2024–2025 Percona LLC 及其关联方
upstream_license: LicenseRef-pg-tde
upstream_notice: /docs/tde/upstream/site/attribution/
upstream_ref: 5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a
upstream_modified: true
weight: 610
upstream_source: percona-20261121
---

> 本页沿用 Percona pg_tde 2.3.0 手册。Mimus 的配套构建、备份工具和跨大版本迁移见 [Mimus PG TDE](/zh/docs/tde/)。

本节介绍支撑 `pg_tde` 的内部组件和工具。

可以通过本节了解加密实现方式、调整配置，并使用高级命令行工具和函数完成诊断与定制。

### 使用参考 {#usage-reference}

介绍 `pg_tde` 的主要操作，包括配置密钥提供商、管理主密钥、设置权限和加密表。

[阅读使用指南](/zh/docs/tde/upstream/advanced-topics/usage-guide/)

### 函数 {#functions}

使用内置函数管理密钥提供商、创建和轮换主密钥、验证加密状态。涵盖 Vault、KMIP、本地提供商的命令，以及查询和验证密钥的工具函数。

[浏览可用函数 →](/zh/docs/tde/upstream/functions/)

### GUC 参数 {#guc-variables}

配置 `pg_tde` 在 PostgreSQL 中的行为：控制 WAL 加密、强制新表加密，以及管理全局提供商继承。包含作用域、默认值和权限要求。

[配置 GUC 参数](/zh/docs/tde/upstream/variables/)

### 流复制 {#streaming-replication}

了解如何通过 `tde_heap` 访问方法配置使用 `pg_tde` 的 PostgreSQL 流复制，涵盖主库和备库配置、密钥管理要求和验证步骤。

[配置 tde_heap 流复制](/zh/docs/tde/upstream/replication/)

[PG.CENTER 双语底本](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/percona/advanced-topics/tech-reference.zh.md) · [上游原文](https://github.com/percona/pg_tde/blob/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a/documentation/docs/advanced-topics/tech-reference.md)
