---
title: D8 统一底座：试过能跑，但不作为方向
description: 把 Percona、OrioleDB、Babelfish 的内核补丁和 MySQL 合进一个内核，四种能力同时加载也能工作；但 ABI 断裂、维护成本最高，不作为 Mimus 的方向。
weight: 80
icon: fa-solid fa-flask
---

| 状态 | 日期 | 适用 |
| --- | --- | --- |
| 否决（保留为研究） | 2026-11-07 | — |

## 背景 {#context}

最直接的"一个底座"是把各家的内核补丁全部合进同一个 PostgreSQL，再把各家扩展装上去。在决定方向之前，先实际做了一遍，看它能不能跑、会撞上什么、维护要多少人力。

## 实验 {#experiment}

合并内核由以下几部分组成，全部为 debug + cassert 构建：

- 官方 PostgreSQL 18.6；
- Percona 补丁（供 `pg_tde`）、OrioleDB 补丁、Babelfish 6.2 补丁；
- Babelfish 侧为 MySQL 准备的小补丁（2 个文件，+36/−5）；
- 研究过程中补上的 3 个内核修正（+30/−10）。

合并时解决了 23 处文本冲突和 7 处隐性冲突。每种模式用一个全新实例测试：

| 模式 | 结果 |
| --- | --- |
| 什么都不加载 | 自带回归 233/233、隔离 123/123；用上游原版 18.6 的 231 项回归与期望输出去测，229 项一致 |
| 透明加密 | 加密表的数据文件和 WAL 均无明文；加密 WAL 下崩溃恢复完整；`pg_tde` 回归 14/14 |
| OrioleDB | 自带回归与纯 OrioleDB 内核的基线逐行相同 |
| SQL Server | TDS 登录、T-SQL 触发器、IDENTITY、表变量、`#temp` 正常；Babelfish 的 JDBC 全套没有跑 |
| MySQL | 全套测试通过，走 Babelfish 的协议接口 |
| 四种同时预加载 | PG、TDS、MySQL 三个端口并存，各自测试无新增失败；MySQL 的 `ENGINE=OrioleDB` 建出 OrioleDB 表，`ENCRYPTION='Y'` 建出加密表 |
{.wide}

## 决定 {#decision}

不把"统一底座"作为 Mimus 的方向。Mimus 只收不破坏 ABI 的补丁（[D1](/docs/design/one-base/)、[D4](/docs/design/add-only/)）。合并底座作为研究成果保留：它证明了各家能力在同一进程模型里并不互相排斥。

## 依据 {#evidence}

- **ABI 断裂。** abidiff：55 处结构体变化，31 处函数签名变化，1 个函数删除，节点编号改变。现成的 pgvector、VectorChord、`vchord_bm25`、`pg_search`、Citus、TimescaleDB 包崩溃。重编后 pgvector 通过；Citus、TimescaleDB、VectorChord 编译不过，需要改源码（OrioleDB 改了接口签名）。
- **运行期冲突。** 一天里找出 4 处运行期冲突，全部出在 OrioleDB × Babelfish、OrioleDB × `pg_tde` 这两种组合上：
  - `pg_tde` 加载后禁用传统的建存储接口，OrioleDB 建表失败；
  - Babelfish 与 OrioleDB 同时加载时出现报错与断言；
  - 默认表访问方法不是 heap 时，T-SQL 临时对象报错；
  - 只开 OrioleDB 时 OrioleDB 表也删不掉，起因是 Babelfish 内核补丁里一处不受开关控制的删表路径改动。
- **维护成本**（研究粗估）：

  | | 薄底座（协议钩子 + Percona） | 合并底座 |
  | --- | --- | --- |
  | 首次集成 | 约 1–1.5 人月 | 约 3–4 人月到 beta |
  | 每个小版本 | 1–2 人日，可与官方同周发布 | 3–5 人日，还要等最慢的分支，18.6 上约 7 周 |
  | 扩展生态 | 复用现成包，抽样验证 | 自建构建矩阵，表访问方法类扩展要移植 |

## 代价 {#consequences}

- 放弃了"一个实例同时提供 SQL Server、MySQL、OrioleDB、TDE"这种组合。需要这种组合的场景只能用研究构建，没有发布计划。
- 合并底座的冲突解决方案和修正不会持续维护。如果以后重新考虑，需要在新版本上重做。

## 未决 {#open}

- 如果 OrioleDB 补丁改写为只加不改（[D7](/docs/design/orioledb/)），Babelfish 的节点改动也能收敛，统一底座的结论需要重新评估。
