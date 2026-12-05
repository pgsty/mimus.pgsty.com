---
title: "连接与扩展"
description: "从原生、MySQL 和 TDS 连接看一张 PostgreSQL 表的访问路径。"
weight: 10
---

## 从连接到表 {#connections}

每个 Mimus 实例都保留原生 PostgreSQL 连接。接入 MySQL 应用时加载 `pg_mysql`；接入 SQL Server 应用时加载 `babelfishpg_tds` 及 Babelfish 的语言和类型扩展。兼容入口有自己的端口和对象命名规则，可以通过原生 PG 检查对应的物理表及角色。

**每个实例最多选择一种兼容协议。** 同一数据目录下的所有数据库共享服务端进程与预加载配置。业务同时需要 MySQL 和 TDS，就部署两个实例。此约定界定产品支持范围，启动时没有强制互斥检查。DocumentDB 单节点引擎和独立 MongoDB 网关已在研究构建上跑通，扩展包和逻辑恢复仍待验收。

## 存储与复制 {#extensions}

`pg_tde` 在本节点加密关系数据，Spock 在节点之间复制逻辑变更。两份数据均需落盘加密时，应在两端分别配置密钥提供者、建立加密表和索引。双节点研究实验用 PyMySQL 和 FreeTDS 写入后读回了加密表中的数据。部署时按实例选定协议，用各自所需的密钥和软件演练接管。[内核补丁分组](/zh/docs/patches/)
