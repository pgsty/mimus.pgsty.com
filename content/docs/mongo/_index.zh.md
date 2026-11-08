---
title: MongoDB
description: "通过 DocumentDB 与无状态网关提供 MongoDB 线协议，尚在规划中。"
weight: 50
icon: fa-solid fa-leaf
sidebar_root_for: self
menus:
  main:
    identifier: docs-mongo
    parent: docs
    weight: 50
    params:
      icon: fa-solid fa-leaf
cascade:
  theme_color: '#16683b'
  theme_color_dark: '#62c98f'
---

MongoDB 驱动和工具连接 27017 端口上的无状态网关。网关把 MongoDB 线协议翻译成对 **DocumentDB** 扩展的调用；
DocumentDB 把 BSON 文档存进 PostgreSQL 表，并把 MongoDB 查询运算符实现为 SQL 函数。Mimus 尚未集成这部分，
各个组件已经能在原生 PostgreSQL 上运行。

| 项目 | 说明 |
| --- | --- |
| 状态 | **规划中（P2）。**Pigsty 已经提供 `mongo` 配置模板：PostgreSQL 18、`documentdb` 扩展和一个 FerretDB 应用。 |
| 端口 | 27017 |
| 网关 | FerretDB，或 DocumentDB 自带的网关；尚未选定 |
| 扩展 | `documentdb_core`、`documentdb`（以及相关的 DocumentDB 扩展） |
| 内核补丁 | 预计不需要；尚未在 Mimus 内核上测试 |
| 许可证 | DocumentDB：MIT；FerretDB：Apache-2.0 |
{.fields}

## 集成前要回答的问题 {#questions}

- Mimus 默认带哪个网关，它和其他网关一起如何部署、如何监控。
- DocumentDB 扩展能否在 Mimus 内核上原样加载（预加载库、对 `pg_cron` 的依赖）。
- 在[统一认证](/docs/intro/auth/)设计里，MongoDB 用户和角色如何映射到 PostgreSQL 角色。
- 哪些 MongoDB 功能不在范围内。这一点以 DocumentDB 与 FerretDB 的兼容性清单为准。

## 来源与署名 {#source}

DocumentDB 在 [documentdb/documentdb](https://github.com/documentdb/documentdb)（原
[microsoft/documentdb](https://github.com/microsoft/documentdb)）开发；FerretDB 在
[FerretDB/FerretDB](https://github.com/FerretDB/FerretDB) 开发。本栏目的部署与扩展说明整理自
[Pigsty 文档](https://pigsty.cc/docs/conf/mongo/)（© PGSTY，CC BY 4.0 / Apache-2.0）。MongoDB 是 MongoDB, Inc.
的商标；Mimus 与 MongoDB, Inc. 无关联。见[许可与署名](/about/license/#adapted)。
