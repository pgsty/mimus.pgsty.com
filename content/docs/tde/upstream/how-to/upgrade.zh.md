---
title: 升级 pg_tde
linkTitle: 升级 pg_tde
description: 在同一 PostgreSQL 大版本内升级 pg_tde；大版本升级应使用 pg_tde_upgrade。
type: docs
translation_notice: en
upstream_link: https://github.com/percona/pg_tde/blob/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a/documentation/docs/how-to/upgrade.md
upstream_name: percona/pg_tde documentation
upstream_copyright: 版权所有 © 2024–2025 Percona LLC 及其关联方
upstream_license: LicenseRef-pg-tde
upstream_notice: /docs/tde/upstream/site/attribution/
upstream_ref: 5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a
upstream_modified: true
weight: 570
upstream_source: percona-20261121
---

> 本页的软件包升级步骤适用于 Percona PostgreSQL。已登记 TDE 的 Mimus 集群跨大版本升级时，使用逻辑导出并恢复到新集群。[Mimus 操作说明](/zh/docs/tde/recovery/#upgrade)

可使用的 `pg_tde` 版本取决于 Percona Distribution for PostgreSQL 的版本。

要使用更新的 `pg_tde`，先确认你的 Percona Distribution for PostgreSQL 版本包含它。

本文介绍同一 PostgreSQL 大版本内的 `pg_tde` 扩展升级。使用 `pg_tde` 的集群要升级 PostgreSQL 大版本，应使用 [pg_tde_upgrade](/zh/docs/tde/upstream/command-line-tools/pg-tde-upgrade/)。

## 开始之前 {#before-you-start}

> [!NOTE]
> `pg_tde` 2.2.0 不兼容低于 17.10 或 18.4 的 Percona Distribution for PostgreSQL。升级 `pg_tde` 前应先升级发行版。

> [!WARNING]
> 加密集群不支持 `pg_upgrade`，使用它会导致数据损坏。服务器可能成功启动，但查询加密表会失败。

## 操作步骤 {#procedure}

1. [升级前执行完整备份](/zh/docs/tde/upstream/how-to/backup-wal-enabled/)。

2. 通过包管理器升级 `pg_tde` 软件包。

3. 重启 `postgresql` 服务。

4. 连接到每个安装了 `pg_tde` 的数据库，执行：

    ```sql
    ALTER EXTENSION pg_tde UPDATE;
    ```

    > [!NOTE]
    > `pg_tde` 的目录版本在补丁版本之间可能没有变化。无论是否变化，都可以安全执行 `ALTER EXTENSION pg_tde UPDATE`。

5. 验证升级：

```sql
SELECT extname, extversion FROM pg_extension WHERE extname = 'pg_tde';
SELECT pg_tde_version();
```

[PG.CENTER 双语底本](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/percona/how-to/upgrade.zh.md) · [上游原文](https://github.com/percona/pg_tde/blob/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a/documentation/docs/how-to/upgrade.md)
