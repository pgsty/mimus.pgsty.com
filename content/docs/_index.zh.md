---
title: 文档
description: Mimus 如何工作，每种协议目前支持什么，各来源项目进展到哪一步。
type: docs
icon: fa-solid fa-book
weight: 10
sidebar_root_for: self
sidebar_root_link_self: true
section_index_columns: 3
menus:
  main:
    identifier: docs
    weight: 10
cascade:
  type: docs
  footer_style: slim
---

Mimus 是一个 PostgreSQL 18 底座，在同一份数据上应答多种数据库与服务的客户端。下面每种协议各有一个栏目，
写明实现方式、当前状态和限制。

## 协议矩阵 {#matrix}

| 协议 | 端口 | 实现 | 状态 |
| --- | --- | --- | --- |
| PostgreSQL | 5432 | 原生 | — |
| [MySQL](/docs/mysql/) | 3306 | OpenHalo 18，`aux_mysql` | 开发预览 |
| [SQL Server](/docs/mssql/) | 1433 | Babelfish | 研究验证 |
| [MongoDB](/docs/mongo/) | 27017 | DocumentDB + 网关 | 规划中 |
| [Redis](/docs/redis/) | 6379 | pgredis，`pg_redis` | 候选版本 |
| [etcd](/docs/etcd/) | 2379 | pgetcd，`pg_etcd` | 候选版本 |
| [S3](/docs/s3/) | 9000 | Silo 上的 pgsilo | MVP 开发中 |
| [Kafka](/docs/kafka/) | 9092 | — | 探索中 |
{.wide}

端口取各协议的惯用默认值。其中几个与同机部署的 Pigsty 组件冲突，见[端口规划](/docs/intro/ports/)。

状态说明：

- **开发预览**：源码已公开，已知缺陷阻碍稳定发布。
- **研究验证**：在研究构建上跑通，不在第一个 Mimus 版本的计划内。
- **规划中**：组件在别处已经存在，集成尚未开始。
- **候选版本**：来源项目已有候选版本，尚未发布。
- **MVP 开发中**：来源项目正在做第一个版本。
- **探索中**：还没有设计和代码。

## 栏目 {#sections}
