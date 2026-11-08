---
title: D6 Babelfish 与 IvorySQL 留在底座之外
description: SQL Server 兼容（Babelfish）和 Oracle 兼容（IvorySQL）继续作为独立内核；Mimus 1 不含 Babelfish，Mimus 2 是否合入待定。
weight: 60
icon: fa-solid fa-door-open
---

| 状态 | 日期 | 适用 |
| --- | --- | --- |
| Mimus 1 已采纳；Mimus 2 待定 | 2026-11-08 | Mimus 1、Mimus 2 |

## 背景 {#context}

最初的设想是一个内核同时兼顾 SQL Server、MySQL、Oracle，再加上 PostGIS、pgvector、Citus、TimescaleDB 这些关键扩展。Babelfish 能作为扩展加载，但它要求的内核补丁很深；IvorySQL 则根本做不成扩展。问题是这两者进底座的代价有多大。

## 决定 {#decision}

- **IvorySQL 留在底座之外。** Oracle 兼容由独立的 IvorySQL 内核提供。底座里只用 `orafce` 提供 Oracle 函数和包，没有 PL/SQL 语法。
- **Babelfish 不进 Mimus 1。** SQL Server 兼容由独立的 Babelfish 内核提供。协议钩子在它上面也能用：Babelfish 6.2 上 MySQL 测试全过。
- **Mimus 2 是否合入 Babelfish 待定。** 合入就意味着 Mimus 从此有自己的 ABI，详见下文。

## 考虑过的方案 {#options}

| 方案 | 结果 |
| --- | --- |
| 一步到位：底座直接带 Babelfish 内核补丁 | 能做；代价是独立 ABI、全量扩展重编、大版本节奏受 Babelfish 制约 |
| 分两步：Mimus 1 不带，Mimus 2 再合入 | 原先的推荐；Mimus 1 能直接复用现成扩展包 |
| **Babelfish、IvorySQL 都作为独立内核**（Mimus 1 采纳） | 底座保持 ABI 兼容；SQL Server、Oracle 用户使用独立内核 |

## 依据 {#evidence}

**Babelfish 改变的是二进制接口本身，不加载它也一样。**

- abidiff：31 处结构体变化，包括 `FuncExpr`、`ParseState`、`Port` 和 GUC 结构；5 处函数签名变化。
- 节点编号：Babelfish 新增了节点类型，把 PostgreSQL 的节点编号守卫从 479 改成 480，`T_OidList` 从 472 变成 473。凡是按节点类型判断的现成二进制都不安全，不论是 C 还是 Rust 写的。
- 现成扩展包实测：
  - Citus 段错误（`list->type == T_List` 断言）；
  - `pg_search` 报 `PgList does not contain oids`；
  - PostGIS、pgvector、TimescaleDB、`pg_cron`、VectorChord 冒烟通过，但这只是没撞上。
- 重编实测：
  - Citus 重编后，还要改一处与 Babelfish 导出函数 `check_log_statement` 的重名，改完测试通过；
  - VectorChord 重编后通过；
  - `pg_search` 的重编没有做。
- 合进底座后还有运行期冲突：在研究用的合并底座上，**只开 OrioleDB** 时 OrioleDB 表就删不掉，起因是 Babelfish 的内核补丁；TDS 登录不接受 `scram-sha-256` 的 HBA 规则，需要给 Babelfish 库单独配一条 `md5` 规则。

**IvorySQL 做不成扩展。** 它改了系统表结构；67 个内核文件里有 314 处 Oracle 模式判断，此外还有大量不受开关控制的改动，共改了 428 个既有文件。要收敛成钩子，工作量以人年计，而且需要 IvorySQL 社区参与，不适合由底座项目单独承担。

## 代价 {#consequences}

- Mimus 1 不提供 SQL Server 和 Oracle 兼容。需要它们的用户继续使用独立内核，也就无法与 TDE、OrioleDB 等能力在同一个实例里组合。
- Pigsty 里的 SQL Server 模板目前还在 PG 17。上游 Babelfish 6.x 已基于 PG 18.6（研究中编过 6.2，回归 233/233），可以先升级这个独立内核。
- 如果 Mimus 2 合入 Babelfish：
  - 所有扩展都要针对 Mimus 重编，Pigsty 要把它当作一个独立的大版本加入构建矩阵；
  - 个别扩展需要改源码；
  - Mimus 的大版本节奏取决于 Babelfish。截至 2026-11-07，Babelfish 还没有 PG 19 分支。
- MySQL 与 T-SQL 同实例时，两套类型转换会互相改变隐式转换与重载解析，建议各用一个数据库。

## 未决 {#open}

- Babelfish 是否进 Mimus 2，取决于两点：一是愿不愿意承担独立 ABI 和扩展重编矩阵；二是 Babelfish 能否把节点和结构体改动收敛成只加不改的形式。后者没有评估过工作量。
- Babelfish 进底座时，是否把它的协议框架与我们的协议钩子合并，见 [D3](/docs/design/mysql-hook/#open)。
