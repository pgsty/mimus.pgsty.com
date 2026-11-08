---
title: 简介
description: "Mimus 是什么，各协议如何接入 PostgreSQL，验证到哪一步，以及路线图。"
weight: 10
icon: fa-solid fa-compass
menus:
  main:
    identifier: docs-intro
    parent: docs
    weight: 10
    params:
      icon: fa-solid fa-compass
---

**Mimus 是一个 PostgreSQL 内核：同一份数据，说多种数据库和服务的"语言"。**

"语言"分三层，各层的接入方式不同：

| 层 | 含义 | 例子 | 接入方式 |
| --- | --- | --- | --- |
| 协议 | 客户端用什么连进来 | PostgreSQL、MySQL、TDS、Redis、etcd、S3 | 会话型协议走内核协议钩子；服务型协议走网关 |
| 方言 | 连进来以后说什么话 | PostgreSQL SQL、MySQL SQL、T-SQL、Oracle 函数、GraphQL | 扩展：语法、函数、类型、改写 |
| 能力 | 数据能做什么 | GIS、向量、全文检索、分布式、时序、加密 | 扩展 |

内核只为会话型协议开口子。其余部分都是扩展，或者通过普通 SQL 访问 PostgreSQL 的网关。
[架构](/docs/intro/architecture/)一页解释为什么这样划分。

Mimus 目前是工作名。它的各个部分今天仍是独立项目：MySQL 对应 OpenHalo 18，SQL Server 对应 Babelfish，
Redis、etcd、S3 分别对应 pgredis、pgetcd、pgsilo。本栏目说明它们如何组合在一起，以及哪些还没有验证。
