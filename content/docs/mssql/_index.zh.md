---
title: "MSSQL (Babelfish)"
linkTitle: "MSSQL"
description: "通过 Babelfish for PostgreSQL 在 TDS 1433 端口接入 MSSQL（SQL Server）客户端，评估与迁移 T-SQL 应用。"
weight: 80
icon: fa-solid fa-server
cascade:
  theme_color: '#0b5cad'
  theme_color_dark: '#78aef0'
---

Mimus 19.0.1 的 SQL Server 兼容能力由 **Babelfish for PostgreSQL** 实现。SQL Server 客户端通过 TDS（Tabular Data Stream，默认 TCP 1433）连接 PostgreSQL 后端，提交 T-SQL。DBA 通过 PostgreSQL 原生连接（默认 5432）初始化 Babelfish、检查物理表并备份集群。

## 从一张表开始 {#start}

在 Rocky Linux 10.3 x86-64 上，FreeTDS 1.5.18 已登录 `master`，写入两行，读回合计 42。PostgreSQL 连接从 `wire` 数据库的 `master_dbo` 模式读到了同样的两行。业务若同时需要 MySQL，请为 TDS 配置单独的实例。依次完成[安装与初始化](/zh/docs/mssql/install/)和[首次 TDS 连接](/zh/docs/mssql/connect/)，即可核对这条路径。

| 要解决的问题 | 对应章节 |
| --- | --- |
| 应用该连哪个逻辑库、用哪个模式和登录名？ | [数据库、模式与角色映射](/zh/docs/mssql/mapping/) |
| 现有驱动、存储过程和事务能否直接使用？ | [T-SQL 与客户端兼容性](/zh/docs/mssql/compatibility/) |
| 如何迁入数据、备份并验证恢复？ | [迁移与运维](/zh/docs/mssql/operations/) |
| 怎样从 TDS 建加密持久表，并核验主键、索引和大字段？ | [通过 TDS 创建加密持久表](/zh/docs/mssql/encrypted-tables/) |
| 存储过程同时用密表和临时表，哪些数据可能明文落盘？ | [临时表、表变量与明文落盘](/zh/docs/mssql/temporary-storage/) |
| 登录、导入或恢复失败时如何排查？ | [已知限制与排障](/zh/docs/mssql/status/) |

## 如何识别本版 {#version}

r4 以 PostgreSQL `REL_19_0` 为底座，内核第 400、401 层接入 Babelfish。内核树 `07fbb73680de` 配套 Babelfish 扩展树 `891436a7f948`。启用加密还需 pg_tde 树 `c62d1e2dceae`。手册中的 FreeTDS 连接示例和加密表测量保留各自的实测构建记录。[配套源码](/zh/docs/reference/patches/base/#components) · [r4 验证范围](/zh/docs/reference/verification/#profiles)

## 上游署名 {#credits}

Babelfish for PostgreSQL 来自 Amazon Web Services、Babelfish 及 PostgreSQL 贡献者。扩展可按 Apache-2.0 或 PostgreSQL License 使用，货币类型源自 EDB / 2ndQuadrant 的 fixeddecimal。修改版 PostgreSQL 内核保留 PostgreSQL License。[上游扩展与声明](https://github.com/babelfish-for-postgresql/babelfish_extensions) · [上游内核](https://github.com/babelfish-for-postgresql/postgresql_modified_for_babelfish)

更多 T-SQL 与迁移资料见 [PG.CENTER 的 Babelfish 手册](https://doc.pg.center/zh/babelfish/)。
