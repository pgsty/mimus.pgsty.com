---
title: "兼容性"
description: "DocumentDB 与网关如何分工实现 MongoDB 兼容、已打包扩展支持的能力，以及在 Mimus 中尚未验证的边界。"
weight: 30
icon: fa-solid fa-list-check
---

Mimus 目前尚未提供 MongoDB 端点，也尚未在 Mimus 补丁内核上测试 DocumentDB 扩展栈。该架构下的 MongoDB 兼容性由两个上游项目共同决定：**DocumentDB**（`documentdb/documentdb`）与线协议网关（**FerretDB** 或 DocumentDB 自带网关），两者分别覆盖不同层次。

各版本的完整命令与运算符兼容清单请直接查阅上游文档：

- **DocumentDB（`v1.0-0`）**：[github.com/documentdb/documentdb](https://github.com/documentdb/documentdb)
- **FerretDB（`v2.7.0`）**：[docs.ferretdb.io](https://docs.ferretdb.io/)

## 两层兼容分工 {#layers}

| 层次 | 组件 | 决定的兼容范围 |
| --- | --- | --- |
| 线协议与会话层 | FerretDB（`2.7.0`）或 DocumentDB 网关 | MongoDB 线协议报文封装（`OP_MSG`）、驱动握手（`hello` / `isMaster`）、连接池管理、线协议认证，以及将客户端命令翻译为 SQL 函数调用 |
| BSON 存储、运算符与索引层 | `documentdb`（`1.0-0`）、`documentdb_core`、`documentdb_extended_rum` | BSON 二进制类型（`documentdb_core.bson`）、比较与数值规则、集合 CRUD、聚合管道执行、RUM 文档路径索引，以及地理空间（`postgis`）、向量（`pgvector`）与全文检索 |
{.wide}

## DocumentDB 1.0 软件包支持的能力 {#capabilities}

按 PGDG 与 Pigsty 已打包分发的 DocumentDB `1.0-0`（支持 PostgreSQL 15–18）文档说明：

- **BSON 类型与路径提取（`documentdb_core`）**：提供 `documentdb_core.bson`（以及 `bsonquery`、`bsonsequence`）存储类型、路径提取函数与运算符（`->`、`->>`、`bson_get_value`、`bson_get_value_text`）、二进制与 JSON 序列化函数（`bson_from_bytea`、`bson_to_bytea`、`bson_json_to_bson`、`bson_to_json_string`），以及 B-tree 和 hash 运算符类（`bson_btree_ops`、`bson_hash_ops`）。其比较、数值提升和索引规则遵循 DocumentDB 的 BSON 实现，不等同于 PostgreSQL 原生 `jsonb`。
- **集合 CRUD 与聚合查询（`documentdb`）**：提供集合管理（`documentdb_api.create_collection`）、文档写入（`documentdb_api.insert_one` 及更新/删除函数）和 BSON 查询与聚合执行函数（`documentdb_api_catalog.bson_aggregation_find`）。
- **文档路径索引（`documentdb_extended_rum`）**：注册面向 BSON 文档与嵌套路径的扩展 RUM 索引访问方法（默认通过 `documentdb.rum_library_load_option = 'require_documentdb_extended_rum'` 启用），支持后台非阻塞唯一索引构建（`documentdb.enableNonBlockingUniqueIndexBuild`，自 `v0.114` 起默认开启）以及 `1.0-0` 默认启用的 posting-tree 与空叶子页 vacuum 清理。
- **地理空间与向量查询**：通过依赖扩展 `postgis` 与 `vector`（`pgvector`）提供地理空间与向量检索能力（`CREATE EXTENSION documentdb CASCADE` 会自动安装这两项依赖）。

## 已知限制与运维边界 {#limitations}

- **不完全等同于所有 MongoDB 服务端版本**：DocumentDB `1.0-0` 与 FerretDB 并未实现所有 MongoDB 版本的全部命令、聚合阶段和边界行为。接入应用前，应针对应用实际使用的查询运算符、索引选项、事务模式、Schema 校验规则与驱动版本做实测验证。
- **支持认证但未实现 MongoDB 角色授权（RBAC）**：
  - 在 Pigsty 的 `mongo` 模板中，FerretDB 默认开启身份认证（`FERRETDB_AUTH: true`）并向 PostgreSQL 校验口令，但**尚未实现 MongoDB 基于角色的授权语义**，不能依靠 MongoDB 角色做权限隔离。
  - 在 DocumentDB `1.0-0` 中，自定义角色 CRUD 与关联后的嵌套 `$lookup` 默认仍处于配置开关关闭状态。
- **组件版本配套要求**：`documentdb`、`documentdb_core` 与 `documentdb_extended_rum` 必须保持同一小版本并执行对应的升级 SQL。由于 FerretDB 发行版会指定首选 DocumentDB 版本，升级网关或扩展后都应重新执行一次带认证的 CRUD 冒烟测试。
- **尚未在 Mimus 内核上验证**：`documentdb` 与 FerretDB 均尚未在 Mimus 补丁内核上测试，也未与 MySQL、TDS 协议扩展做同实例共存测试。
