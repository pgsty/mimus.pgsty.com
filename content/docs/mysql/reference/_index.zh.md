---
title: "参考"
description: "aux_mysql 扩展的参数、认证插件与方言映射。"
weight: 40
icon: fa-solid fa-book-bookmark
---

`aux_mysql` 扩展通过 `postgresql.conf` 中的 `mysql.*` GUC 参数配置，并在 3306 端口直接复用 PostgreSQL 的认证凭据与 TLS 栈。

- [参数](/docs/mysql/reference/parameters/)
  全部 `mysql.*` GUC 参数的默认值、生效时机（重载或重启）以及在 `v18.6` 与本地修复提交中的行为。
- [认证](/docs/mysql/reference/authentication/)
  `caching_sha2_password`（快速认证缓存、TLS、RSA-OAEP）与 `mysql_clear_password` 如何对照 PostgreSQL 的 `pg_authid` 凭据和 `pg_hba.conf` 完成校验。
{.cards}

## 扩展创建的 Schema {#schemas}

在 `mysql.database`（默认 `postgres`）中安装 `aux_mysql` 后，扩展会在用户 schema 之外创建三个内部 schema：

| Schema | 用途 |
| --- | --- |
| `mysql` | 存放核心函数（约 1,800 个）、运算符（约 500 个）、域类型（`tinyint`、`mediumint`、`* unsigned`、`binary`、`varbinary`、`year`）、排序规则（`case_insensitive`、`case_sensitive`）及辅助函数（`mysql.setval`、`mysql.getenv`），位于 MySQL 会话 `search_path` 的末尾。 |
| `mys_infor_schema` | 支撑 MySQL `information_schema` 查询的兼容视图（`TABLES`、`COLUMNS`、`STATISTICS`、`SCHEMATA`、`CHARACTER_SETS`、`COLLATIONS`）。 |
| `mys_sys` | 承接对 MySQL `sys` 库查询的目标 schema（由解析器自动映射，从而避免与 Babelfish 或 IvorySQL 自带的 `sys` schema 冲突）。 |
{.fields}
