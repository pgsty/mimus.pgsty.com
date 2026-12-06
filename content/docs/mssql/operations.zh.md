---
title: "迁移与运维"
description: "规划 SQL Server 迁移切换，在两个端点核对数据，并按已有恢复证据选择备份方法。"
weight: 50
---

## 迁入 SQL Server 应用 {#migration}

1. 如果输入是 SQL Server 的 .bak 文件，先在 SQL Server 上还原。再从源端导出应用 DDL，包括过程、触发器、登录名、数据库用户及授权，同时盘点驱动动态生成的 SQL。Babelfish Compass 可标出需要检查的语法，再到匹配的 Mimus 构建上验证这些路径及应用自己的查询。[Babelfish 上游迁移指南](https://babelfishpg.org/docs/usage/migration/)
2. 选定映射模式和排序规则，通过 TDS 创建用户数据库和所需角色，按依赖顺序回放 DDL。对存储过程，核对调用者实际读取的结果集、类型和返回状态。导入时若有子句被忽略或改写，逐项判断语义能否接受。
3. 用计划投产的驱动导入一批有代表性的数据。按主键范围对比行数、NULL 数、合计以及可能发生舍入或截断的值，核对下一次插入所用的标识列或序列状态。按[物理模式映射](/zh/docs/mssql/mapping/#lookup)，分别从 TDS 和 PG 读回。
4. 在一致的数据切点演练切换。停源端写入，或捕获并补齐末段变更。以应用日常登录名检查事务，两端对账后再切写入流量。保留源库，并记录切换后新写入的数据如何核对和补回。

## 选择实例边界 {#coexistence}

TDS 与原生 PostgreSQL 入口可以并用。需要 MySQL 时，使用单独的实例和数据目录，即使两个应用连接不同的逻辑库也一样。同一实例内各库共享预加载配置、角色和启动依赖。[连接架构](/zh/docs/concepts/architecture/#connections)

早期 Rocky x86-64 双节点研究实验曾同时加载两个方言、TDE 和 Spock。FreeTDS 与 PyMySQL 在预先建立的加密表上互读写，验证了该表的存储与复制路径。实际部署仍须逐实例选择兼容入口。[数据库映射](/zh/docs/mssql/mapping/) · [Spock 复制](/zh/docs/spock/)

## 物理备份与恢复验证 {#physical}

随备份记录内核树、扩展版本、`shared_preload_libraries` 和 `SHOW mimus_required_features` 的值。安装 Babelfish 组件会登记集群依赖。恢复时须配齐匹配内核，并在启动时加载 `babelfishpg_tds`。若启用 TDE，备份和 WAL 所需的原密钥提供者及历史密钥必须可用。

前序 PG19 集成构建上，JDBC 向持久加密表写入 2 和 40，`VACUUM FULL` 重写了物理文件。在 **WAL 始终为明文**的条件下，流式物理备份通过校验。停源实例后，用原密钥从备份启动，PG 和 TDS 均读得两行、合计 42，PG 确认表仍加密。若 WAL 正在加密或备份可能跨过历史加密区段，使用配套的 Percona 加密流备工具（`pg_tde_basebackup -E -Fp -X stream`）。在独立数据目录完成恢复，从两个端点分别读取已提交的数据。[PG TDE 手册](/zh/docs/tde/) · [Percona 备份恢复说明](/zh/docs/tde/upstream/how-to/restore-backups/)

## 逻辑归档与升级 {#logical}

完成两行数据示例后，以操作系统用户 `postgres` 在原 shell 使用 **Mimus 配套工具**，连接同一 PG 套接字。为归档新建目录，`pg_dump` 连接物理库，`pg_restore -l` 读取本地归档。匹配树上实测清单含 `BABELFISHCHECKS` 和 `TABLE DATA master_dbo mimus_probe`。

```sh
backup_dir="$(mktemp -d)"
pg_dump -Fc -d wire -f "$backup_dir/wire.dump"
pg_restore -l "$backup_dir/wire.dump"
```

Mimus 的工具可用 `--bbf-database-name` 选择逻辑库。单个逻辑库的导出会省略服务器登录名，应另行盘点全局对象、数据库用户、映射和授权。本次列出归档清单验证了导出。在最终制品上独立还原完整 Babelfish 逻辑库，并核对用户、属主、过程及 TDS 读回，仍待验收。应先在另一个实例还原并对账，再把归档计作可恢复备份。[上游导出范围与恢复检查](https://github.com/babelfish-for-postgresql/postgresql_modified_for_babelfish/blob/c50592ce4ff05d53d7d0e3d5aa1cb267a9e1348e/src/bin/pg_dump/dump_babel_utils.c)

导出工具会在归档中加入检查，要求恢复目标的 **PostgreSQL `server_version_num`** 和 **Babelfish 迁移模式**分别与源端一致。因此，小版本不同也可能被拒绝。本版尚无验收通过的 Babelfish 跨大版本原地升级路径。若源或目标有 TDE 标记，配套 `pg_upgrade` 及其预检也会拒绝。需要更换版本或布局时，应新建目标，重建可兼容的应用 DDL 和角色，通过已验证的导入导出路径迁移业务数据，对账后再退役原库。同一 PG19 内换二进制、使用原版本恢复物理备份，各有不同的成立条件。
