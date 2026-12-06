---
title: MongoDB
description: "19.0.1-r4 已验收的单节点 DocumentDB 1.2 网关与历史 PG18 / FerretDB 部署参考。"
weight: 90
icon: fa-solid fa-leaf
cascade:
  theme_color: '#16683b'
  theme_color_dark: '#62c98f'
---

r4 在 Debian 13 amd64 上验证了单节点 DocumentDB 与独立的 DocumentDB 网关。驱动连接网关，DocumentDB 在 PostgreSQL 表里存放 BSON。实例保留原生 PG 管理入口。两条逻辑恢复路径均通过网关按原集合名读回 63 份文档。[r4 的网关与恢复范围](/zh/docs/concepts/architecture/#documentdb)

## 早期 PG18 对照环境 {#questions}

本栏目保留 Pigsty 的 PostgreSQL 18、DocumentDB 1.0 与 FerretDB 部署示例。r4 使用单节点 DocumentDB 1.2 和独立网关，分布式模块依赖的 Citus 不在 Mimus 支持范围。评估旧示例时请分别核对驱动、认证、调度任务及集合目录的恢复。

## 来源与署名 {#source}

DocumentDB 在 [documentdb/documentdb](https://github.com/documentdb/documentdb)（原
[microsoft/documentdb](https://github.com/microsoft/documentdb)）开发；FerretDB 在
[FerretDB/FerretDB](https://github.com/FerretDB/FerretDB) 开发。本栏目的部署与扩展说明整理自
[Pigsty 文档](https://pigsty.cc/docs/conf/mongo/)（© PGSTY，CC BY 4.0 / Apache-2.0）。MongoDB 是 MongoDB, Inc.
的商标；Mimus 与 MongoDB, Inc. 无关联。见[许可与署名](/zh/license/#adapted)。
