---
title: D1 一个底座，能力按需加载
description: 不再为每种兼容能力各维护一个内核，而是一个薄补丁的 PostgreSQL 底座，各种能力以扩展形式按需加载。
weight: 10
icon: fa-solid fa-layer-group
---

| 状态 | 日期 | 适用 |
| --- | --- | --- |
| 已采纳 | 2026-11-07 | Mimus 1 起 |

## 背景 {#context}

PostgreSQL 生态里的兼容与增强方案，几乎都是"内核补丁 + 扩展"，而且每家单独维护一个内核：

- Babelfish：SQL Server；
- IvorySQL：Oracle；
- OrioleDB：新存储引擎；
- Percona：透明加密；
- openHalo：MySQL。

Pigsty 把它们分别打包成独立的内核分支。代价有三：

- 每个分支各跟各的 PostgreSQL 大版本，进度不一。
- 同一个实例只能用一种能力。
- 每个分支都要单独构建扩展包，或者干脆没有。

## 决定 {#decision}

维护一个底座：官方 PostgreSQL 加一层薄的内核补丁。补丁只提供通用的钩子和注册接口，本身不带任何兼容功能。各种能力做成扩展，按需加载：

- 什么都不加载时，行为就是原生 PostgreSQL。
- 加 `pg_tde` 得到透明加密，加 `aux_mysql` 得到 MySQL 协议与方言，以此类推。
- 通常一个实例只开一种模式；同时加载几种也允许，但不作为承诺。

"语言"分三层：协议、方言、能力。各层怎样接入，见[架构](/docs/intro/architecture/)。

## 考虑过的方案 {#options}

| 方案 | 结果 |
| --- | --- |
| 维持现状：每种能力一个内核分支 | 能用，但各分支版本落后程度不一，扩展生态要逐个分支重建 |
| 统一底座：把各家内核补丁全部合进一个内核，要求能同时启用 | 实测能跑，但 ABI 与官方 PG 不兼容，维护成本最高，见 [D8](/docs/design/unified-base/) |
| **薄底座 + 按需加载**（采纳） | 只收不破坏 ABI 的补丁；破坏 ABI 的分支留在底座之外 |

## 依据 {#evidence}

- **"什么都不加载就是原生 PG"在行为上成立。** 研究用的合并底座（Percona 18.6.1 + OrioleDB + Babelfish + MySQL 补丁）不加载任何扩展时，上游 18.6 的 231 项回归里 229 项输出一致。差异两处：一条语法错误信息多了 "at or near"，`pg_stat_io` 多出 OrioleDB 新增的后台进程类型。
- **薄底座在二进制上也成立。** PG 18.6 + 协议钩子上，回归 231/231；PGDG 现成的 PostGIS、pgvector、Citus、TimescaleDB、`pg_cron` 包原样加载通过，见 [D9](/docs/design/extensions/)。
- **同库共存的冲突可以规避。** IvorySQL 与 `aux_mysql` 都要创建 `varchar → bigint` 一类的类型转换。`aux_mysql` 建转换前先检查是否已存在，存在就跳过（55 处）。Babelfish 自己也有 229 条 `CREATE CAST`。所以 MySQL 与 T-SQL 建议各用一个数据库。

## 代价 {#consequences}

- 底座只能收对 ABI 无害的补丁。Babelfish、IvorySQL、OrioleDB 这类深度改动的分支，暂时只能留在外面（[D6](/docs/design/babelfish-ivorysql/)、[D7](/docs/design/orioledb/)）。
- 每种能力的扩展要自己承担语义。例如 MySQL 的语法、类型和函数全部在扩展里，跟 PostgreSQL 大版本时要随之调整。
- "同一份数据说多种语言"是卖点，但跨协议使用扩展能力还完全没有测过，见[验证状态](/docs/intro/status/#unverified)。

## 未决 {#open}

- 多种能力同时加载时，哪些组合要正式支持、哪些只是"允许"，尚未定义。
- 底座是否需要统一的"方言解析器分派"接口，让 Babelfish、IvorySQL、MySQL 的解析入口走同一个钩子：研究提出过，没有设计。
