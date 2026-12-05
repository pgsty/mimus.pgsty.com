---
title: Snowflake
description: Snowflake 序列基于 int8 与 sequence，为分布式多主复制生成节点唯一、趋势有序的 64 位 ID。
weight: 30
upstream_source: pgedge-snowflake-20261121
upstream_link: https://github.com/pgEdge/snowflake/blob/9506e1bd5c1f8f8c22df43bdc3efd2b00398ddd8/docs/index.md
upstream_modified: true
upstream_ref: 9506e1bd5c1f
source_kind: pinned-release-tag
translation_status: translated
translation_notice: en
translator: PGSTY 社区
linkTitle: Snowflake
icon: fa-solid fa-book-open
type: docs
---

> Snowflake 2.6.1 上游参考。Mimus 19.0.1 已整合的 pgEdge 扩展为 [Spock 5.0.15](/zh/docs/spock/)；Snowflake 在 Mimus 上的兼容性尚待验证。

> [!NOTE] 版本说明
> 本版英文来源为 **v2.6.1**，固定于 `9506e1bd5c1f`。本页中文已按该版本完成全文译校。部署前请核对[版本与来源](/zh/docs/spock/upstream/about/attribution/)。


使用 [`Snowflake` 序列](https://github.com/pgEdge/snowflake?tab=readme-ov-file#snowflake-sequences-for-postgresql)可以充分利用分布式多主复制解决方案提供的优势。Snowflake 是一个 PostgreSQL 扩展，提供通过 int8 和序列生成唯一 ID，可用来替代 PostgreSQL 内置的 bigserial 数据类型。

在内部，snowflake 是 64 位整数，对外表示为 bigint 值。这 64 位被划分为若干位段：

* bit 63 —— 未使用（int8 的符号位）
* bits 22-62 —— 毫秒精度时间戳
* bits 12-21 —— 唯一的 pgEdge Distributed Postgres 节点号
* bits 0-11 —— 一毫秒内的计数器
* 时间戳是 41 位无符号值，表示毫秒精度，起算时间为 2023-01-01。
* 计数器是 12 位无符号值，每次分配 ID 时递增。它可提供每毫秒 4096 个唯一 ID，即每秒 400 万个 ID。
* 节点号是全局集群内 PostgreSQL 实例的 10 位唯一标识符。该值通过 `snowflake.node` GUC 在 `postgresql.conf` 文件中设置。

Snowflake 序列让你能够：

* 在不同区域添加或修改数据，同时确保事务序列唯一。
* 无须管理员手工维护编号方案，也能保证事务标识符唯一。
* 比较不同节点生成 ID 的时间。各节点的时钟误差以及从分配 ID 到提交之间的间隔，都会影响观察到的顺序。

Snowflake 序列也能减轻网络延迟可能扰乱分布式事务序列的担忧。

一个 Snowflake 序列由时间戳、计数器和唯一节点标识符组成；这些组成部分的位宽设计确保可提供超过 18 万亿个唯一序列号。该扩展支持多种命令和[函数](/zh/docs/spock/upstream/snowflake/snowflake-functions/)，可简化[创建新的 Snowflake 序列](/zh/docs/spock/upstream/snowflake/creating/)或[转换既有序列](/zh/docs/spock/upstream/snowflake/converting/)。

## 继续阅读 {#continue-reading}

- [Snowflake 变更日志](/zh/docs/spock/upstream/snowflake/changelog/)
- [将 PostgreSQL 序列转换为 Snowflake 序列](/zh/docs/spock/upstream/snowflake/converting/)
- [在新集群中创建 Snowflake 序列](/zh/docs/spock/upstream/snowflake/creating/)
- [审查表元数据中的序列定义](/zh/docs/spock/upstream/snowflake/review-seq/)
- [Snowflake 函数](/zh/docs/spock/upstream/snowflake/snowflake-functions/)

---

[上游原文](https://github.com/pgEdge/snowflake/blob/9506e1bd5c1f8f8c22df43bdc3efd2b00398ddd8/docs/index.md) · `9506e1bd5c1f` · Copyright (c) 2023–2026, pgEdge, Inc.; portions Copyright the PostgreSQL Global Development Group and The Regents of the University of California. [PostgreSQL 许可证](/zh/docs/spock/upstream/about/license/)。

中文译校：PGSTY 社区。

[PG.CENTER 双语底本](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/snowflake/_index.zh.md)
