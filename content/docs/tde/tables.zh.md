---
title: "启用 TDE 并建立加密表"
description: "配置预加载、建立库级密钥，检查表和主键的加密状态。"
weight: 10
---

## 准备测试数据库 {#enable}

准备含 `pg_tde` 动态库、扩展 SQL 和控制文件的配套 Mimus 19.0.1。在新测试集群的 `postgresql.conf` 中将 `pg_tde` 加入 `shared_preload_libraries`，保留原有必要库，使用配套服务端重启。以管理员身份用 `psql` 连到要建表的数据库。

在服务器的 `PGDATA` 外建目录 `/var/lib/mimus-keys`，属主为数据库服务账号，权限为 0700。选用新文件名，由服务端管理密钥环。文件提供者适合本地演练；同时持有备份和可读密钥环的人能够恢复数据。

## 建表并验证 {#table}

```sql
CREATE EXTENSION pg_tde WITH SCHEMA public;

SELECT pg_tde_add_database_key_provider_file(
    'lab_provider', '/var/lib/mimus-keys/lab.per');
SELECT pg_tde_create_key_using_database_key_provider('lab_key', 'lab_provider');
SELECT pg_tde_set_key_using_database_key_provider('lab_key', 'lab_provider');

CREATE TABLE public.ledger (
    id integer PRIMARY KEY,
    balance integer NOT NULL
) USING tde_heap;
INSERT INTO public.ledger VALUES (1, 100);

SELECT id, balance FROM public.ledger;
SELECT pg_tde_is_encrypted('public.ledger'::regclass) AS table_encrypted,
       pg_tde_is_encrypted('public.ledger_pkey'::regclass) AS index_encrypted;
SHOW mimus_required_features;
```

预期读回 `(1,100)`，两个加密标志均为真，能力列表中含 `tde`。要转换已有堆表，配置好数据库密钥后执行 `ALTER TABLE ... SET ACCESS METHOD tde_heap`。这个操作会重写表，需要预留表锁、磁盘空间和备份窗口。

## 哪些对象受到保护 {#coverage}

加密表的数据、索引和外置 TOAST 值均在覆盖范围内。分区父表本身不存行，需要逐个核对实际存数据的分区。原生 PG 的 `CREATE TEMP TABLE` 可以使用 `tde_heap`。Babelfish 的表变量、`#` 临时表和临时 `SELECT INTO` 使用 `heap`，要求运行登录关闭强制加密。[T-SQL 临时对象与明文落盘](/zh/docs/mssql/temporary-storage/)

系统目录、统计信息、对象名以及查询溢写的临时文件仍可读。普通堆表保持明文。逻辑导出会产生可读数据，导出介质与传输路径需要单独保护。WAL 有独立的加密开关。[密钥和 WAL 配置](/zh/docs/tde/keys/)

整理加密表使用 PostgreSQL 19 原生的 `REPACK`，操作后核验表、索引及 TOAST 的加密状态。外部扩展 pg_repack 不在支持范围内。[存储兼容性](/zh/docs/guides/extensions/#storage)
