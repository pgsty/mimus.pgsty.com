---
title: 架构与设计原理
linkTitle: 架构与原理
description: 理解 Mimus 如何在同一个 PostgreSQL 19.0 内核之上整合会话型协议钩子、无状态服务网关、透明加密、多主复制与扩展生态。
weight: 30
icon: fa-solid fa-diagram-project
aliases: ["/docs/intro/"]
cascade:
  theme_color: '#3a4f7a'
  theme_color_dark: '#93aee0'
---

Mimus 出发自一个清晰的工程命题：与其为关系型、MySQL、MSSQL、文档、键值、配置协调和对象存储分别维护割裂的数据孤岛，不如让不同客户端协议共同读写同一个 PostgreSQL 19.0 存储引擎。

## 三个清晰的架构层次 {#three-layers}

- **线缆协议层**决定客户端如何建连：会话型数据库协议（`PostgreSQL :5432`、`MySQL :3306`、`MSSQL :1433`）通过精简内核钩子直接交给后端进程处理；高并发服务型协议（`MongoDB :27017`、`Redis :6379`、`etcd :2379`、`S3 :9000`）经无状态网关多路复用后访问数据库。
- **方言层**决定建连后说什么语言：PostgreSQL SQL、MySQL SQL（`pg_mysql`）、T-SQL（`Babelfish`）、BSON 查询（`DocumentDB`）以及 Oracle 兼容函数包（`orafce`）均以扩展形态加载。
- **核心能力层**守护、复制并增强同一批 MVCC 物理表：透明数据与日志加密（[PG TDE](/zh/docs/tde/)）、多主可写逻辑复制（[pgEdge](/zh/docs/spock/)）、地理空间（`PostGIS`）、向量检索（`pgvector`、`VectorChord`）以及 PostgreSQL 19 原生 `REPACK`。

请继续阅读下方的连接路径拆解与实例隔离边界。
