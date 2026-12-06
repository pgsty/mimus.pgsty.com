---
title: 文档总览
linkTitle: 文档
description: 基于 PostgreSQL 19.0 的 Mimus 四象限文档体系：快速上手教程、操作指南、架构原理、参考手册与各协议分册。
weight: 10
type: docs
icon: fa-solid fa-book
sidebar_root_for: self
sidebar_root_link_self: true
no_list: true
outputs: [HTML, RSS, print, markdown, LLMSFULL]
cascade:
  type: docs
---

Mimus 在同一个 **PostgreSQL 19.0** 底座上整合多种线缆协议、透明数据加密、多主逻辑复制与 PostgreSQL 扩展生态。文档按“文档四象限”组织核心主线，并为每项引擎能力与协议提供独立分册。

## 文档四象限 {#quadrants}

{{< cards >}}
{{< card title="快速上手教程" link="/zh/docs/tutorials/" icon="fa-solid fa-graduation-cap" badge="从这里开始" >}}
开箱即用的分步实验：从源码构建 Mimus、跑通 MySQL 与 psql 跨协议共享表、加密首张表，以及搭建双主节点。
{{< /card >}}
{{< card title="操作与运维指南" link="/zh/docs/guides/" icon="fa-solid fa-screwdriver-wrench" badge="工程操作" >}}
面向任务的运维手册：实例与端口规划、认证配置、物理备份与历史密钥保管、原生 REPACK 与故障接管。
{{< /card >}}
{{< card title="架构与设计原理" link="/zh/docs/concepts/" icon="fa-solid fa-diagram-project" badge="架构设计" >}}
解析会话型协议钩子与无状态服务网关的分工、单实例协议隔离原则、数据目录门禁以及排除边界。
{{< /card >}}
{{< card title="参考手册" link="/zh/docs/reference/" icon="fa-solid fa-table-list" badge="技术规格" >}}
八大协议与能力总表、GUC 参数与预加载矩阵、19.0.1-r4 产品验收数据以及 000–401 内核补丁清单。
{{< /card >}}
{{< /cards >}}

## 核心引擎能力 {#capabilities}

{{< cards >}}
{{< card title="PG TDE" link="/zh/docs/tde/" icon="fa-solid fa-lock" badge="pg_tde 2.3" >}}
基于本地文件、Vault 或 KMIP 主密钥透明加密堆表、B-tree 索引、TOAST 与集群 WAL，附完整 Percona 上游参考手册。
{{< /card >}}
{{< card title="pgEdge" link="/zh/docs/spock/" icon="fa-solid fa-network-wired" badge="Spock 5.0.15" >}}
在可写 PostgreSQL 19 节点间实现异步多主逻辑复制与确定性冲突裁决，附 Spock、LOLOR、SafeSession 与 Snowflake 手册。
{{< /card >}}
{{< /cards >}}

## 线缆协议与服务网关 {#protocols}

{{< cards >}}
{{< card title="MySQL" link="/zh/docs/mysql/" icon="fa-solid fa-fish" badge="3306 · 已验收" >}}
基于 OpenHalo 会话协议钩子与 `pg_mysql 1.0`，将 MySQL 逻辑库直接映射为 PostgreSQL 模式。
{{< /card >}}
{{< card title="MSSQL" link="/zh/docs/mssql/" icon="fa-solid fa-server" badge="1433 · 已验收" >}}
基于 Babelfish for PostgreSQL 提供 TDS 登录与 T-SQL 支持，覆盖加密持久表读写。
{{< /card >}}
{{< card title="MongoDB" link="/zh/docs/mongo/" icon="fa-solid fa-leaf" badge="27017 · 已验收" >}}
单节点 DocumentDB 1.2 引擎配合独立网关，将 BSON 文档集合存放在 PostgreSQL 表中。
{{< /card >}}
{{< card title="Redis" link="/zh/docs/redis/" icon="fa-solid fa-bolt" badge="6379 · 候选版" >}}
`pgredis` Go 网关配合 `pg_redis` 扩展，支持 Redis 7 命令与业务 SQL 在同一事务中提交或回滚。
{{< /card >}}
{{< card title="etcd" link="/zh/docs/etcd/" icon="fa-solid fa-circle-nodes" badge="2379 · 候选版" >}}
`pgetcd` gRPC 网关配合 `pg_etcd` 扩展，在 PostgreSQL 表中维护修订号、Watch 流与租约。
{{< /card >}}
{{< card title="S3" link="/zh/docs/s3/" icon="fa-solid fa-bucket" badge="9000 · MVP" >}}
基于 Silo 的 `pgsilo` 后端，将对象分片、多版本元数据与 IAM 策略统一存入 PostgreSQL。
{{< /card >}}
{{< card title="Kafka" link="/zh/docs/kafka/" icon="fa-solid fa-bars-staggered" badge="9092 · 探索中" >}}
围绕分区日志、位点推进与消费者组如何映射到 PostgreSQL 的开放架构问题梳理。
{{< /card >}}
{{< card title="协议与能力矩阵" link="/zh/docs/reference/matrix/" icon="fa-solid fa-compass" badge="5432 · 原生" >}}
横向对比包含原生 PostgreSQL 5432 在内的八种协议、内核依赖、开源许可与当前成熟度。
{{< /card >}}
{{< /cards >}}
