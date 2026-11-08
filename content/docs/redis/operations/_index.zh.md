---
title: "运维"
description: "安装、构建、加固、升级、备份与恢复 pgredis。"
weight: 60
icon: fa-solid fa-gears
---

`pgredis` 部署包含两个与 PostgreSQL 18 协同运行的组件：位于数据库服务器内部的 `pg_redis` C 扩展，以及监听 Redis 线协议端口的无状态 `pgredis` Go 网关。由于全部持久化状态都保存在 PostgreSQL 表与预写日志（WAL）中，日常运维直接使用标准 PostgreSQL 工具管理角色权限、扩展升级、备份与崩溃恢复。

## 运维指南 {#guides}

{.cards}
- ### [安装](/docs/redis/operations/install/)
  从 Linux 开发归档包安装 `pgredis` 与 `pg_redis`，启用扩展并执行安装后核对。
- ### [从源码构建](/docs/redis/operations/build/)
  从源码编译 `pgredis` 与 `pg_redis` 所需的工具链、头文件、Makefile 目标与测试套件。
- ### [认证与权限](/docs/redis/operations/security/)
  配置 PostgreSQL 原生角色认证、Redis ACL 模式、SQL 能力授权与 TLS 监听。
- ### [升级与恢复](/docs/redis/operations/upgrade/)
  执行 `ALTER EXTENSION pg_redis UPDATE`、配置后台维护 worker，以及使用 PostgreSQL 工具备份和恢复数据。
