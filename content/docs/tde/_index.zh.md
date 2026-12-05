---
title: PG TDE
description: 用 pg_tde 2.3 加密指定表，为使用原密钥恢复数据做好准备。
weight: 30
icon: fa-solid fa-lock
menus:
  main:
    identifier: docs-tde
    parent: docs
    weight: 30
    params:
      icon: fa-solid fa-lock
---

如果磁盘或物理备份中的指定表必须凭主密钥才能读取，可以使用 PG TDE。PostgreSQL 读取页面时解密，拥有 SQL 读权限的用户仍能看到数据。制定恢复方案时要分别保管物理备份，以及读取该备份所需的全部密钥。

1. 在新数据库中[启用扩展，建立并验证加密表](/zh/docs/tde/tables/)。
2. [选择密钥提供者，决定是否加密 WAL](/zh/docs/tde/keys/)。WAL 加密作用于整个集群。
3. 正式依赖备份前，[在另一实例中恢复并读回数据](/zh/docs/tde/recovery/)。

使用 SQL Server 客户端时，DBA 在物理 PG 库配置密钥，应用在 TDS 逻辑库中建表和读写。[通过 TDS 创建加密持久表](/zh/docs/mssql/encrypted-tables/) · [T-SQL 临时对象与明文落盘](/zh/docs/mssql/temporary-storage/)

Mimus 使用 Percona `pg_tde` 2.3 及配套 PG19 内核与工具。在任一数据库安装扩展，都会登记整个集群的恢复要求。[100 / 101 补丁](/zh/docs/patches/tde/)说明了内核会检查哪些条件。[Percona 文档](https://docs.percona.com/pg-tde/)

## Percona pg_tde 2.3.0 手册 {#upstream}

[完整上游手册](/zh/docs/tde/upstream/)包括[加密覆盖范围](/zh/docs/tde/upstream/index/tde-encrypts/)、[密钥提供者](/zh/docs/tde/upstream/global-key-provider-configuration/)、[SQL 函数](/zh/docs/tde/upstream/functions/)、[配置参数](/zh/docs/tde/upstream/variables/)和[命令行工具](/zh/docs/tde/upstream/command-line-tools/)。上游发行版本为 2.3.0，Mimus 使用的 SQL 扩展版本为 `2.3`，另含[配套源码改动](/zh/docs/patches/base/#components)。已有 Mimus 数据目录的恢复与跨大版本迁移遵循 [Mimus 恢复步骤](/zh/docs/tde/recovery/)。
