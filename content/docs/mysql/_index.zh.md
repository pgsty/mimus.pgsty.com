---
title: MySQL
description: "来自 OpenHalo 18 的 MySQL 协议与方言：协议钩子加 aux_mysql 扩展。"
weight: 30
icon: fa-solid fa-fish
sidebar_root_for: self
menus:
  main:
    identifier: docs-mysql
    parent: docs
    weight: 30
    params:
      icon: fa-solid fa-fish
cascade:
  theme_color: '#00627a'
  theme_color_dark: '#57b8cf'
---

MySQL 应用、驱动和 `mysql` 命令行从 3306 端口连入，PostgreSQL 客户端从 5432 连入，访问的是同一批表。
实现是 **OpenHalo 18**：PostgreSQL 18.6、一个通用协议钩子，以及承载 MySQL 协议、方言与语义的
`aux_mysql` 扩展。

| 项目 | 说明 |
| --- | --- |
| 状态 | **开发预览。**源码已公开：[pgsty/openhalo](https://github.com/pgsty/openhalo)，tag `v18.6`。2026-11-07 的对抗审查发现了阻断发布的问题，修复进行中。 |
| 端口 | 3306（`mysql.port`） |
| 对外版本号 | `5.7.32-log`（`mysql.halo_mysql_version`） |
| 内核 | PostgreSQL 18.6 + 协议钩子（12 个文件，+357/−18）；不改系统表与解析节点，现成 PGDG 扩展可直接加载 |
| 扩展 | `aux_mysql`，默认预加载，并在 `mysql.database` 中自动创建 |
| 许可证 | 钩子：PostgreSQL License；`aux_mysql`：GPL-3.0，派生自 openHalo。包含它的构建按 GPL-3.0 分发。 |
{.fields}

## MySQL 如何映射到 PostgreSQL {#mapping}

- **连接**就是普通的 PostgreSQL 后端进程：计入 `max_connections`，出现在 `pg_stat_activity` 中，
  遵循 `pg_hba.conf`。
- **数据库**：一个 MySQL 数据库对应 `mysql.database`（默认 `postgres`）里的一个 schema。扩展会在这个库里
  添加全局类型转换，所以 PostgreSQL 应用最好放在其他库。
- **密码**：`caching_sha2_password` 校验的是 PostgreSQL 的 SCRAM 或 MD5 凭据，同一个密码两种协议通用。
- **存储选项**：`ENGINE=` 映射到同名的表访问方法；装了 `pg_tde` 时，`ENCRYPTION='Y'` 映射到 `tde_heap`。
  `AUTO_INCREMENT` 变成标识列。
- **语义**：字符串列默认大小写不敏感，`/` 返回 DECIMAL，事务中失败的语句只回滚它自己。

## 试一试 {#try}

```bash
mysql -h 127.0.0.1 -P 3306 -u postgres
```

```sql
create database app;  use app;
create table t (id int auto_increment primary key, name varchar(20));
insert into t(name) values ('Alice'), ('bob');
select * from t where name = 'ALICE';
```

从 PostgreSQL 一侧，在 `postgres` 库里以 `app.t` 就能看到同样的行。

## 已知差距 {#gaps}

- `SHOW WARNINGS`、`SHOW ERRORS`、`SHOW STATUS`、`SHOW VARIABLES LIKE`；`information_schema` 只映射了一部分，
  会影响图形工具和 ORM。
- 开启语句级回滚时，一个事务里超过 64 条写语句会溢出子事务缓存。
- `bigint unsigned` 上限为 2^63−1；不支持零日期；没有存储过程、`KILL`、`COM_CHANGE_USER` 和 Unix 套接字。
- 同一个键并发删除再插入时，PostgreSQL 的 MVCC 与 InnoDB 的锁定读行为不同。

## 来源与署名 {#source}

OpenHalo 18 由 PGSTY 维护，是 [openHalo](https://www.openhalo.org/) 的分支。MySQL 语法和 `aux_mysql`
函数库来自 openHalo，同步到上游提交 `90fc8d7`。Halo、HaloBase 与 openHalo 是 Halo Tech Co., Ltd. 的商标。
见[许可与署名](/about/license/#adapted)。
