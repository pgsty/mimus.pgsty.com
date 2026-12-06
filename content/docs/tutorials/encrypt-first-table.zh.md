---
title: 用 PG TDE 加密第一张表
linkTitle: 加密第一张表
description: 配置本地密钥提供者，创建使用 tde_heap 访问方法的加密表，并验证透明落盘加密与集群启动门禁。
weight: 30
---

## 配置预加载与本地密钥文件 {#provider}

在已安装 `pg_tde` 的 `/usr/mimus-19` 实例上，将 `pg_tde` 加入 `shared_preload_libraries`，重启服务并准备仅数据库属主可读写的密钥目录：

```sh
sudo install -d -m 0700 -o postgres -g postgres /var/lib/mimus-keys

psql -X -d postgres -c "ALTER SYSTEM SET shared_preload_libraries = 'pg_tde';"
pg_ctl -D /var/lib/mimus/data restart
```

在 `postgres` 库中创建扩展并设置主密钥：

```sql
CREATE EXTENSION pg_tde WITH SCHEMA public;

SELECT pg_tde_add_database_key_provider_file(
    'lab_provider', '/var/lib/mimus-keys/lab.per');
SELECT pg_tde_create_key_using_database_key_provider(
    'lab_key', 'lab_provider');
SELECT pg_tde_set_key_using_database_key_provider(
    'lab_key', 'lab_provider');
```

> [!IMPORTANT] 生产密钥托管
> 本地密钥文件仅适用于开发与功能验证。生产环境应将主密钥托管在 HashiCorp Vault 或 KMIP 服务中，详见[密钥与 WAL 加密](/zh/docs/tde/keys/)。

## 创建并验证加密表 {#encrypt}

使用 `USING tde_heap` 创建带主键索引与长文本列的业务表，并检查其加密状态：

```sql
CREATE TABLE public.ledger (
    id      integer PRIMARY KEY,
    memo    text NOT NULL,
    balance bigint NOT NULL
) USING tde_heap;

INSERT INTO public.ledger VALUES (1, repeat('confidential-', 200), 50000);
SELECT pg_tde_is_encrypted('public.ledger'::regclass);
```

`pg_tde_is_encrypted` 返回 `t`。主表堆页面、主键 B-tree 索引以及线外 TOAST 表在磁盘上均已加密，同时对原生 SQL、MySQL（`pg_mysql`）与 TDS（`Babelfish`）查询保持透明。

## 检查集群启动门禁 {#guard}

查看数据目录记录的必需特性：

```sql
SHOW mimus_required_features;
-- 返回：tde
```

一旦 `tde` 写入 `mimus_required_features`，若后续启动或物理恢复漏配 `pg_tde` 预加载，Mimus 会在启动阶段直接拒绝放行，防止缺少存储解密钩子时误操作加密目录。关于物理备份与离线验页，请继续阅读 [PG TDE 手册](/zh/docs/tde/)。
