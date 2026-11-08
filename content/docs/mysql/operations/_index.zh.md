---
title: "运维"
description: "构建、打包、测试 OpenHalo 18，并与 openHalo 上游保持同步。"
weight: 50
icon: fa-solid fa-gears
---

本节介绍如何编译与打包 OpenHalo 18、运行 PostgreSQL 与 MySQL 验证套件，以及在 openHalo 上游演进时重新生成语法与 SQL 层。

- [构建与安装](/docs/mysql/operations/install/)
  构建依赖、`configure` 选项、VPATH 与 PGXS 构建、RPM 打包布局、远程访问配置以及升级边界。
- [测试](/docs/mysql/operations/testing/)
  在预加载 `aux_mysql` 的条件下运行 PostgreSQL 回归与隔离测试、自带 MySQL 测试套件、外部驱动、`sysbench` 以及扩展冒烟检查。
- [跟进上游](/docs/mysql/operations/upstream/)
  使用 `port_grammar.py` 与 `port_aux_sql.py` 从 `pg14` 分支重新生成 `mys_gram.y` 与 `aux_mysql.sql`，以及上游截至 `90fc8d7` 的 36 个提交的处理明细。
{.cards}
