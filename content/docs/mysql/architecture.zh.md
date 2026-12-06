---
title: "协议、方言与来源"
description: "跟踪连接进入 PostgreSQL 的过程，核对内核、扩展来源与原作者。"
weight: 70
aliases: ["/docs/mysql/design/"]
---

## 从 TCP 连接到数据表 {#flow}

300 补丁引入 OpenHalo 服务端钩子。预加载扩展在启动时注册 TCP 监听。建立连接时，PostgreSQL 后端进行 MySQL 握手，选择 `mysql.database` 对应的原生数据库并认证 PostgreSQL 角色。在接收业务 SQL 前，后端会确认该库中已安装扩展。客户端发送的数据库名在此库内选择 schema。[300/301 内核补丁](/zh/docs/reference/patches/mysql/)

## 解析与执行 {#translation}

扩展负责 MySQL 语法、支持的 DDL/DML 改写、兼容类型和函数，以及 MySQL 结果包编码；PostgreSQL 负责计划、执行与存储。301 补丁整合方言限定的类型转换、专用排序比较器、外键检查和启动依赖。原生客户端使用 PostgreSQL 协议和解析器访问同一套目录。[两种入口的 SQL 行为](/zh/docs/mysql/compatibility/)
{#extension-design}

### 原生库中的名称 {#schemas}

示例 MySQL 数据库 `app` 映射为 schema `app`。扩展还安装自己的 schema：`mysql` 存放兼容对象，`mys_informa_schema` 提供 information_schema 兼容层，另外还有 `performance_schema` 与 `mys_sys`。迁移时单独导出业务对象，由目标扩展安装过程创建扩展成员。
{#mapping}

## 识别本版构建 {#identity}

| 组件 | 19.0.1-r4 对应身份 |
|---|---|
| 原生内核 | `pgsty/mimus` 提交 `0d8a551aa121`，树 `07fbb73680de`，已在 PostgreSQL `REL_19_0` 上整合九层内核补丁。 |
| OpenHalo 内核来源 | 300 的上游输入来自 `pgsty/openhalo` 的 `a7e6d509db7f`；301 承载 Mimus 适配。 |
| 独立扩展 | `pgsty/pg_mysql` 提交 `1e631f9802c5`，树 `53dd9be3e87b`。用配套内核的 `pg_config` 直接构建此提交。`pg_extension.extversion` 和 `pg_get_loaded_modules()` 均报告 `1.0`。 |
| MySQL 协议 | 握手、`VERSION()` 和 `@@version` 均返回 `mysql.compat_version`，默认 `5.7.32-log`。`@@version_comment` 返回 `mimus`。 |

## 来源与许可 {#openhalo-1}

语法、早期 SQL 定义和兼容例程源于易景科技（Halo Tech）的 PostgreSQL 14 项目。PGSTY 将其移植到 PostgreSQL 18/19，并从 OpenHalo 的 `aux_mysql` 提取独立扩展 `pg_mysql`，由 PGSTY PTE. LTD. 的冯若航维护。早期跨内核实验属于 OpenHalo 18 的移植历史。[OpenHalo 源码](https://github.com/pgsty/openhalo/tree/a7e6d509db7fb3149c92ddc109ef9478fb107447) · [早期移植记录](/zh/blog/mysql-as-a-postgresql-18-extension/#abi-and-portability)

独立扩展沿用 GPL-3.0-or-later，保留易景科技（Halo Tech Co., Ltd.）与 openHalo.org 的 2019–2026 原始版权声明，以及解析器作者 Jet C.X. ZHANG 的署名。源码另列 PGSTY PTE. LTD.（2026）、PostgreSQL Global Development Group（1996–2026）及加州大学董事会（1994）。源于 PostgreSQL 的部分和关键词工具保留 PostgreSQL License。完整声明随源码的 `LICENSE`、`COPYRIGHT` 和 `3party-legal-notices` 分发。[易景科技原始版权声明](https://github.com/HaloTech-Co-Ltd/openHalo/blob/90fc8d777c3f111d4c8d236625bb15b5d4b19d7c/COPYRIGHT)

### 其他内核 {#matrix}

本手册中的用例要求 Mimus 19.0.1 配套的服务端回调与模块。早期 IvorySQL、Babelfish 移植实验使用了其他内核和扩展身份。在本版 Mimus 上使用 SQL Server 协议时，应使用配套 Babelfish 扩展。[SQL Server 手册](/zh/docs/mssql/) · [加密表访问方法](/zh/docs/mysql/operations/#storage-options)
{#comparison}
