---
title: "参数"
description: "aux_mysql 的全部 mysql.* 参数，及其默认值、是否需要重启和作用。"
weight: 10
icon: fa-solid fa-sliders
---

`aux_mysql` 扩展必须通过 `shared_preload_libraries = 'aux_mysql'` 预加载（`initdb` 生成的默认 `postgresql.conf` 已包含该项）。扩展使用 `mysql.*` 前缀定义全部参数，与 openHalo 1.0 内核内置配置保持同名。

## `v18.6`（`60e7a225`）中的参数 {#parameters}

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `mysql.listener_on` | `on` | 是否启用 MySQL 协议 TCP 监听器。级别：`postmaster`（需重启）。 |
| `mysql.port` | `3306` | MySQL 协议监听器的 TCP 端口（`0`–`65535`）；设为 `0` 时禁用监听。级别：`postmaster`（需重启）。 |
| `mysql.listen_addresses` | `listen_addresses` | MySQL 监听器的绑定地址列表（逗号分隔）；未设置（`NULL`）时继承 PostgreSQL 的 `listen_addresses`。级别：`postmaster`（需重启）。 |
| `mysql.database` | `postgres` | MySQL 客户端连入的目标 PostgreSQL 数据库。每个 MySQL 数据库（`CREATE DATABASE`、`USE`）对应此数据库内的一个 schema。级别：`sighup`（重载生效）。 |
| `mysql.auto_create_extension` | `on` | 在 `v18.6` 中，恢复完成后启动后台进程（`aux_mysql setup`）在 `mysql.database` 内执行 `CREATE EXTENSION IF NOT EXISTS aux_mysql`（备库与 `pg_upgrade` 期间不运行）。级别：`postmaster`（需重启）。 |
| `mysql.halo_mysql_version` | `5.7.32-log` | 在 MySQL 握手包、`version()` 和 `@@version` 中报告的服务端版本号。低于 `8.0` 时握手包通告默认排序规则 `45`（`utf8mb4_general_ci`）；`8.0` 及以上通告 `255`（`utf8mb4_0900_ai_ci`）。级别：`sighup`（重载生效）。 |
| `mysql.default_authentication_plugin` | `caching_sha2_password` | 初始握手包向客户端通告的认证插件：`caching_sha2_password` 或 `mysql_clear_password`。级别：`sighup`（重载生效）。 |
| `mysql.auth_cache_size` | `1024` | 共享内存中 `caching_sha2_password` 快速认证缓存的最大用户条目数（`0`–`1000000`）。设为 `0` 时禁用缓存，每次登录均走完整认证。级别：`postmaster`（需重启）。 |
| `mysql.rsa_private_key_file` | `mysql_rsa_private_key.pem` | 非 TLS 连接下用于 `caching_sha2_password` 公钥交换的 RSA 私钥文件。相对路径相对于数据目录解析；文件不存在时在首次启动时自动生成。级别：`postmaster`（需重启）。 |
| `mysql.statement_rollback` | `on` | 开启时，事务块内的每条语句在隐藏保存点下运行，失败语句仅回滚自身；设为 `off` 时，语句报错会中止整个事务。级别：`user`（支持会话级 `SET`）。 |
| `mysql.default_collation` | `case_insensitive` | 未显式指定 `COLLATE` 的字符串列默认使用的排序规则（位于 `mysql` schema 下）。设为空串 `''` 时保留数据库默认排序规则。级别：`user`（支持会话级 `SET`）。 |
| `mysql.parser` | `mysql` | MySQL 协议连接上客户端顶层查询使用的语法解析器：`mysql` 或 `postgres`（同时接受别名 `postgresql`）。级别：`user`（支持会话级 `SET`）。 |
{.fields meta="default"}

## 本地修复提交中的参数变化（未推送） {#post-review}

针对审查发现的 `F04a` 与 `F16a`，本地提交 `9dc937f`（尚未推送至 `github.com/pgsty/openhalo`）调整了两项配置行为：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `mysql.max_allowed_packet` | `67108864` | 入站 MySQL 报文及累计 `COM_STMT_SEND_LONG_DATA` 的字节上限（`1024`–`1073741823`，默认 64 MiB），同步反映在 `@@max_allowed_packet` 中。级别：`sighup`（重载生效）。在 `v18.6` 中该参数未注册，`@@max_allowed_packet` 恒为 `536870912`。 |
| `mysql.auto_create_extension` | `on` | 移除启动时的后台建扩展进程，改为在首个已认证超级用户建立 MySQL 连接时同步安装（带扩展锁串行化）；纯 PostgreSQL 连接（`pg_dump`、`pg_restore`、`psql`）不会触发自动安装。级别：`postmaster`（需重启）。 |
{.fields meta="default"}

## 已移除的 openHalo 1.0 参数 {#removed}

从 openHalo 1.0（`v1.0-pg14`）迁移 `postgresql.conf` 时，需清理以下旧参数：

| 1.0 参数 | OpenHalo 18 中的行为 |
| --- | --- |
| `database_compat_mode` | 已移除。该参数不带命名空间前缀，若保留在 `postgresql.conf` 中会导致 PostgreSQL 18 启动时报 `FATAL: unrecognized configuration parameter`。 |
| `mysql.ci_collation` | 上游已在 `6d871d5` 中移除。大小写敏感性在 18 中完全由列排序规则与 `mysql.default_collation` 决定。由于带有 `mysql.` 自定义前缀，配置文件中残留该行不会阻断启动，但仅作无效占位，不产生实际效果。 |
{.fields}
