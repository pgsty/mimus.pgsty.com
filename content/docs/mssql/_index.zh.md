---
title: SQL Server
description: "来自 Babelfish 的 TDS 与 T‑SQL，已在研究构建上验证，计划进入 Mimus 2。"
weight: 40
icon: fa-brands fa-microsoft
sidebar_root_for: self
menus:
  main:
    identifier: docs-mssql
    parent: docs
    weight: 40
    params:
      icon: fa-brands fa-microsoft
cascade:
  theme_color: '#0b5cad'
  theme_color_dark: '#78aef0'
---

SQL Server 客户端在 1433 端口说 TDS 协议、发送 T-SQL。实现是 **Babelfish for PostgreSQL**：内核补丁加四个扩展。
它在 Mimus 研究底座上能与 MySQL 同时运行。它计划进入 **Mimus 2**，而不是第一个版本，因为它的内核补丁会改变
PostgreSQL 的 ABI。

| 项目 | 说明 |
| --- | --- |
| 状态 | **研究验证。**研究底座（PostgreSQL 18.6）上的 Babelfish 6.2；TDS 与 MySQL 同实例运行，各自测试通过。 |
| 端口 | 1433 |
| 内核 | Babelfish 内核补丁：93 个头文件，改了解析节点结构和节点编号 |
| 扩展 | `babelfishpg_common`、`babelfishpg_money`、`babelfishpg_tds`、`babelfishpg_tsql` |
| 许可证 | Babelfish 扩展：Apache-2.0；修改版 PostgreSQL：PostgreSQL License |
{.fields}

## 测过什么 {#tested}

- TDS 登录；T-SQL 的 `AFTER` 与 `INSTEAD OF` 触发器、`IDENTITY`、表变量、`#temp` 临时表。
- 有一个 `TRY … CATCH` 用例里，"给 `IDENTITY` 列显式赋值"的错误没有被 CATCH 捕获。各种配置下表现一致，
  尚未与官方 Babelfish 内核比对。
- 在 Babelfish 内核上，MySQL 走 Babelfish 自带的协议接口，不需要那 12 个文件的协议钩子。
- Babelfish 的 JDBC 全套（1,973 项）以及 .NET、Python TDS 驱动**都没有跑**。

## 使用前须知 {#notes}

- TDS 登录不接受 `scram-sha-256` 的 HBA 规则，要给 Babelfish 库单独加一条 `md5` 规则。
- TDS 与 MySQL 最好分库。
- Babelfish 模式的实例不宜同时当普通 PostgreSQL 用。预加载 Babelfish 后，上游回归有 2 项不同（原生
  `GRANT 角色` 会去找 Babelfish 的管理角色）；在集群里初始化 Babelfish 之后变成 9 项。
- 所有扩展都要针对 Babelfish 内核重编。现成的 Citus 会崩溃，现成的 `pg_search` 会报错。

## 来源与署名 {#source}

Babelfish for PostgreSQL 是 [babelfish-for-postgresql](https://github.com/babelfish-for-postgresql)
组织的开源项目。本栏目的部分内容整理并改编自 Babelfish 项目网站文档（`babelfish_project_website`，提交 `f468c5ed`），
© Babelfish for PostgreSQL contributors，采用 Apache-2.0 许可证（上游网站 README 致谢章节另记有 BSD-3-Clause 声明）。
Microsoft 与 SQL Server 是 Microsoft Corporation 的商标；Mimus 与 Microsoft 无关联。见[许可与署名](/about/license/#adapted)。
