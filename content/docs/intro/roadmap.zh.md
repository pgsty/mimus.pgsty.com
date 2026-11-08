---
title: 路线图
description: Mimus 分两步走：先做 ABI 兼容的底座，再加 SQL Server，因为 Babelfish 会改变内核 ABI。
weight: 50
icon: fa-solid fa-road
---

## 唯一的大决定：Babelfish 进不进内核 {#babelfish-decision}

Babelfish 改了 93 个头文件，包括解析树节点结构。**只要内核里带它的补丁，不管加不加载 Babelfish，
Mimus 的二进制接口就和官方 PostgreSQL 不同：**

- 现成扩展包可能出错。Babelfish 既改了结构体布局，也改了节点编号（`T_OidList` 从 472 变成 473）。
  实测 Citus（C）段错误，`pg_search`（Rust）报错；PostGIS、pgvector、TimescaleDB、VectorChord 冒烟通过，
  但这只是没撞上。
- 所有扩展都要针对 Mimus 重编。Pigsty 要把 Mimus 当作一个独立的大版本加进构建矩阵，个别扩展还要改源码
  （Citus 有一处函数重名）。
- Mimus 的大版本节奏会被 Babelfish 卡住：Babelfish 目前没有 PostgreSQL 19 分支。

所以 Mimus 分两步走。

## 阶段 {#stages}

| 阶段 | 内容 | 前提 / 粗估 |
| --- | --- | --- |
| 0（已完成） | OpenHalo 18：PostgreSQL 18.6 + 协议钩子 + `aux_mysql`，钉死为基线 | 2026-11-07 已完成对抗审查，阻断问题修复中 |
| 1：Mimus 1 | 见 [Mimus 1](#mimus-1) | 内核部分约 1–1.5 人月；网关部分取决于 pgredis、pgetcd、pgsilo / `pgs3` 各自的成熟度 |
| 2：Mimus 2 | 见 [Mimus 2](#mimus-2) | 约 2–2.5 人月到 beta，不含逐个扩展的修复；大版本节奏受 Babelfish 制约 |
| 3（可选） | MongoDB（DocumentDB 网关）、GraphQL / REST 打包、PostgreSQL 19 | Babelfish 有 PG 19 分支之前，Mimus 19 只能先发不带 TDS 的版本 |

## Mimus 1：ABI 兼容 {#mimus-1}

- **内核**：PostgreSQL 18 + 协议钩子 + Percona 存储层补丁（供 `pg_tde` 使用）。
- **协议**：PostgreSQL、MySQL、Redis、etcd、S3。
- **扩展**：[核心扩展集](/docs/intro/scope/#extensions)，直接复用 PGDG / Pigsty 现成的扩展包，
  可以与官方小版本同周发布。
- **工作项**：端口规划和统一认证设计；Redis、etcd、S3 网关随 Pigsty 打包；核心扩展集的生态检查放进每次发布的
  CI；跨协议访问扩展能力的测试。
- **起点**：OpenHalo 18。

## Mimus 2：加入 SQL Server {#mimus-2}

- 在同一个源码仓库里合入 Babelfish 内核补丁和协议框架。
- 从这一刻起，Mimus 有自己的 ABI 和自己的扩展构建矩阵。
- 跑 Babelfish 的 JDBC 全套测试。
- 跟大版本的节奏取决于 Babelfish。

如果坚持一步到位，就是直接做第 2 步：能做，代价是上面三条。

## 再往后 {#later}

- `pg_tde` 所需的内核补丁没有进上游，PostgreSQL 19 确定没有，PostgreSQL 20 可能性也低。至少 PG 18、
  PG 19 两代 Mimus 都要自带这套补丁。见[内核](/docs/kernel/)。
- 协议钩子是通用的。等它在 Mimus 里站稳之后，可以考虑提交上游。
