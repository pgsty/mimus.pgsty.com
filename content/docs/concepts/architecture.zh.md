---
title: 统一内核、协议钩子与无状态网关
linkTitle: 内核、钩子与网关
description: 解析会话型协议钩子与无状态服务网关如何汇聚到同一套 PostgreSQL 19.0 物理表、透明加密与逻辑复制引擎。
weight: 10
aliases: ["/docs/intro/architecture/"]
---

## 两类线缆协议的分工 {#protocol-classes}

PostgreSQL 采用“每连接一进程”模型。Mimus 据此将数据库与服务协议划分为两类，使内核改动严格收敛在有状态的数据库会话协议上：

| 维度 | 会话型数据库协议 | 服务型 API 协议 |
| --- | --- | --- |
| 覆盖协议 | PostgreSQL（`5432`）、MySQL（`3306`）、MSSQL（`1433`） | MongoDB（`27017`）、Redis（`6379`）、etcd（`2379`）、S3（`9000`） |
| 连接特征 | 有状态长会话：绑定事务上下文、会话变量、临时对象与 SQL 方言 | 成千上万并发短请求、长期挂载的 Watch 订阅、HTTP / gRPC / RESP 流 |
| 接入路径 | Postmaster 将客户端套接字交给后端进程，由扩展钩子接管协议循环 | 外部无状态网关多路复用海量客户端连接，收敛为少量后端 SQL 连接 |
| 内核补丁 | 需要：OpenHalo 协议钩子（`300`/`301`）与 Babelfish 接口（`400`/`401`） | 无需内核改动：数据模型与事务语义全部封装在 C / SQL 扩展中 |

## 从客户端连接到物理表 {#connections}

![Mimus 19.0.1 内核分层图：原生 PostgreSQL 5432 与单实例兼容监听器运行在九层 PostgreSQL 19.0 补丁栈之上，并结合 PG TDE 与 pgEdge Spock](/images/arch-zh-light.svg)
{.mimus-diagram .only-light}

![Mimus 19.0.1 内核分层图：原生 PostgreSQL 5432 与单实例兼容监听器运行在九层 PostgreSQL 19.0 补丁栈之上，并结合 PG TDE 与 pgEdge Spock](/images/arch-zh-dark.svg)
{.mimus-diagram .only-dark}

每个 Mimus 实例都在 `5432` 端口保留原生 PostgreSQL 入口。加载 `pg_mysql` 后可提供 MySQL 线缆协议接入；加载 `babelfishpg_tds` 及其配套语言扩展后可提供 MSSQL TDS 接入。各兼容入口将逻辑数据库映射为 PostgreSQL 模式，DBA 随时可以通过 `psql` 检查底层物理表、角色权限、索引与备份状态。

**每个实例最多启用一种兼容协议**（`MySQL`、`MSSQL` 或 `MongoDB`）。同一 `PGDATA` 目录下的所有数据库共享后端进程与 `shared_preload_libraries`；同时需要 MySQL 与 MSSQL 的系统应分别部署两个实例。

## 单节点 MongoDB 网关 {#documentdb}

在 Debian 13 amd64 的 `19.0.1-r4` 验收中，Mimus 验证了单节点 DocumentDB 1.2 引擎与独立 MongoDB 网关（`27017`）。MongoDB 客户端驱动连接网关，BSON 文档存放在可通过 `5432` 管理的 PostgreSQL 表内。两种逻辑恢复路径——用 `pg_restore -N cron` 排除调度表并重建默认任务，或先暂停 `pg_cron`、在同一事务内卸载新建默认任务再完整恢复历史任务——均由 PyMongo 按原集合名准确读回全部 63 份文档。

## 加密存储、多主复制与扩展协同 {#extensions}

`pg_tde` 在本节点磁盘上加密表页面、索引、TOAST 与 WAL；`spock` 在可写节点之间异步复制逻辑变更；`PostGIS`、`pgvector`、`VectorChord`、`orafce` 与 `pg_cron` 等扩展直接作用于同一套系统目录与存储引擎。当加密表同时加入双向复制时，需在两端节点分别配置密钥提供者并创建加密表。九层内核补丁的逐层边界见[内核补丁清单](/zh/docs/reference/patches/)。
