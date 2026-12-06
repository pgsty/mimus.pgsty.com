---
title: 预加载配置与服务端参数
linkTitle: 参数与预加载速查
description: 汇总 Mimus 支持的 shared_preload_libraries 组合，以及内核、MySQL、MSSQL、PG TDE 与 pgEdge 核心 GUC 参数。
weight: 20
---

## 预加载组合矩阵 {#preload}

每个 `PGDATA` 实例先选定一种客户端入口形态，再按需组合 `pg_tde` 与 `spock`。以下全部 12 种组合均已通过 `19.0.1-r4` 预加载与扩展安装顺序验收（`97/97`）：

| 实例入口形态 | `shared_preload_libraries` 配置示例 |
| --- | --- |
| 仅原生 PostgreSQL | `''`、`'pg_tde'`、`'spock'`、`'pg_tde, spock'` |
| PostgreSQL + MySQL | `'pg_mysql'`、`'pg_tde, pg_mysql'`、`'pg_mysql, spock'`、`'pg_tde, pg_mysql, spock'` |
| PostgreSQL + MSSQL | `'babelfishpg_tds'`、`'pg_tde, babelfishpg_tds'`、`'babelfishpg_tds, spock'`、`'pg_tde, babelfishpg_tds, spock'` |

## 核心集群参数 {#core-gucs}

| 参数名 | 生效级别 | 用途 |
| --- | --- | --- |
| `mimus_required_features` | 只读（`SHOW`） | 展示数据目录已登记并在启动阶段强制校验的特性标识（如 `tde` 等） |
| `default_table_access_method` | 会话 / 库 / 全局 | 设为 `tde_heap` 后，新建持久表默认启用透明数据加密 |
| `wal_level` | 重启生效 | 使用 `spock` 逻辑复制时必须设为 `logical` |
| `track_commit_timestamp` | 重启生效 | 参与 `spock` 冲突裁决的所有节点必须设为 `on` |
| `output_plugin_libraries` | 重启生效 | 在运行 `spock` 的 PostgreSQL 19 节点上配置 `'pgoutput,spock_output'` |

## 线缆协议参数 {#protocol-gucs}

| 参数名 | 所属组件 | 默认值 | 用途 |
| --- | --- | --- | --- |
| `mysql.listener_on` | `pg_mysql` | `on` | 控制预加载 `pg_mysql` 后是否启动 MySQL 线缆协议监听 |
| `mysql.port` | `pg_mysql` | `3306` | MySQL 线缆协议监听的 TCP 端口 |
| `mysql.database` | `pg_mysql` | `'postgres'` | 承载 MySQL 逻辑数据库模式映射的目标 PostgreSQL 库 |
| `babelfishpg_tds.listen_addresses` | `Babelfish` | `'*'` | TDS 监听器绑定的网络地址 |
| `babelfishpg_tds.port` | `Babelfish` | `1433` | TDS 协议监听的 TCP 端口 |
| `babelfishpg_tsql.database_name` | `Babelfish` | `'babelfish_db'` | 承载 Babelfish 逻辑数据库与目录对象的 PostgreSQL 库 |
| `babelfishpg_tsql.migration_mode` | `Babelfish` | `'single-db'` | 逻辑数据库映射模式（`single-db` 或 `multi-db`） |
{.wide}

## 加密与复制参数 {#engine-gucs}

| 参数名 | 所属组件 | 用途 |
| --- | --- | --- |
| `pg_tde.wal_encrypt` | `pg_tde` | 配置全局密钥提供者后开启集群级 WAL 加密（需重启生效） |
| `pg_tde.enforce_encryption` | `pg_tde` | 强制要求新建表使用加密访问方法，拒绝创建明文表 |
| `spock.conflict_resolution` | `spock` | 行级写冲突裁决策略（如 `last_update_wins`、`first_update_wins`、`keep_local` 或 `error`） |
| `spock.enable_ddl_replication` | `spock` | 控制复制集合的自动 DDL 传播行为 |

各组件的完整参数说明请参阅 [MySQL 服务端配置](/zh/docs/mysql/reference/)、[PG TDE 手册](/zh/docs/tde/)与 [pgEdge 手册](/zh/docs/spock/)。
