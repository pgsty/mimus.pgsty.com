---
title: 用 MySQL 写入，用 PostgreSQL 读取
linkTitle: 跨协议共享表
description: 在 3306 端口启用 MySQL 协议监听，用 MySQL 客户端建表写入，再从 5432 端口的 psql 查询同一张物理表。
weight: 20
---

## 预加载 pg_mysql {#preload}

基于[编译并启动首个 Mimus 实例](/zh/docs/tutorials/build-and-run/)创建的实例，配置 `pg_mysql` 预加载，在 `3306` 端口开启监听，为登录角色设置口令，并在 `postgres` 库中创建扩展：

```sh
psql -X -d postgres <<'SQL'
ALTER SYSTEM SET shared_preload_libraries = 'pg_mysql';
ALTER SYSTEM SET mysql.listener_on = on;
ALTER SYSTEM SET mysql.port = 3306;
ALTER SYSTEM SET mysql.database = 'postgres';
ALTER ROLE postgres WITH PASSWORD 'ChangeMe_Lab_2026!';
SQL

pg_ctl -D /var/lib/mimus/data restart
psql -X -d postgres -c "CREATE EXTENSION pg_mysql;"
```

请确认 `pg_hba.conf` 允许来自 `127.0.0.1/32` 的本地 TCP 口令登录（`scram-sha-256` 或 `md5`）。

## 通过 MySQL 客户端建表并写入 {#mysql-write}

使用标准 `mysql` 命令行客户端连接 TCP `3306` 端口，创建逻辑数据库 `app` 并写入两行数据：

```sh
mysql -h 127.0.0.1 -P 3306 -u postgres -p'ChangeMe_Lab_2026!' <<'SQL'
CREATE DATABASE app;
USE app;
CREATE TABLE notes (
    id   INT PRIMARY KEY AUTO_INCREMENT,
    body VARCHAR(40) NOT NULL
);
INSERT INTO notes (body) VALUES ('written over 3306'), ('shared MVCC row');
SELECT DATABASE(), @@version, @@version_comment;
SQL
```

MySQL 中的每个逻辑数据库都映射为 `mysql.database`（默认为 `postgres`）下的一个同名 PostgreSQL 模式。

## 通过 PostgreSQL 原生连接读取同一张表 {#psql-read}

现在从 `5432` 端口使用原生 `psql` 直接查询刚刚提交的数据行：

```sh
psql -X -h 127.0.0.1 -p 5432 -U postgres -d postgres \
  -c "SELECT id, body FROM app.notes ORDER BY id;"
```

```text
 id |       body
----+-------------------
  1 | written over 3306
  2 | shared MVCC row
(2 rows)
```

两个协议会话共享同一个缓冲池、同一条 WAL 日志流与同一张物理关系表（`app.notes`）。关于驱动矩阵、TLS 配置与 SQL 语法细节，请参阅 [MySQL 手册](/zh/docs/mysql/)。
