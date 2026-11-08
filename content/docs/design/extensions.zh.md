---
title: D9 扩展生态：三档兼容与核心扩展集
description: 用"现成包可用、重编即可、需改源码"三档衡量内核分支对扩展的影响；Mimus 1 对核心扩展集承诺第一档，并在每次发布时回归。
weight: 90
icon: fa-solid fa-puzzle-piece
---

| 状态 | 日期 | 适用 |
| --- | --- | --- |
| 已采纳（CI 未接入） | 2026-11-07 | Mimus 1 起 |

## 背景 {#context}

Mimus 要求 PostGIS、pgvector、Citus、TimescaleDB 这些关键扩展，以及 VectorChord 这类 Rust 扩展都能用。判断一个内核分支能不能进底座，最直接的办法是把扩展装上去试。

## 决定 {#decision}

扩展兼容分三档：

| 档 | 含义 | 维护成本 |
| --- | --- | --- |
| 第一档：现成包可用 | PGDG / Pigsty 为官方 PG 编译的包原样加载 | 零：复用整个扩展仓库 |
| 第二档：重编即可 | 针对该内核从源码重编，不改代码 | 要为该内核维护一套构建矩阵 |
| 第三档：需改源码 | 不改扩展源码就编译不过或运行出错 | 要为每个扩展维护补丁 |

Mimus 1 对核心扩展集承诺第一档。每次发布都把核心扩展集装进底座做冒烟回归。核心扩展集包括：

- PostGIS、pgvector、VectorChord；
- `vchord_bm25` 与 `pg_tokenizer`；
- Citus、TimescaleDB、`pg_cron`、`pg_tde`、`pgs3`。

完整列表见[范围](/docs/intro/scope/#extensions)。

## 依据 {#evidence}

方法：把为 PG 18 编译的现成包原样复制进各内核的安装目录，每个扩展起一个全新实例，执行一组代表性操作：

- 建索引并查询，或做分布式、压缩、定时任务操作；
- 崩溃的扩展再从源码重编。

数据为 2026-11-07，EL9 aarch64，debug + cassert，只证明实际执行过的那些操作。

| 扩展 | 类型 | 原生 18.6 | 协议钩子 | Percona 18.4.2 | Babelfish 6.2 | OrioleDB | 合并底座 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PostGIS | C | 现成 | 现成 | 现成 | 现成 | 现成 | 现成 |
| pgvector | C，索引 | 现成 | 现成 | 现成 | 现成 | 重编 | 重编 |
| Citus | C | 现成 | 现成 | 现成 | 改源码 ¹ | 改源码 | 改源码 |
| TimescaleDB | C | 现成 | 现成 | 重编 ² | 现成 | 改源码 | 改源码 |
| `pg_cron` | C | 现成 | 现成 | 现成 | 现成 | 现成 | 现成 |
| `orafce` | C | 现成 | 现成 | — | 现成 | 现成 | 现成 |
| VectorChord | Rust，索引 | 现成 | 现成 | — | 现成 | 崩溃 | 改源码 |
| `vchord_bm25` + `pg_tokenizer` | Rust，索引 | 现成 | 现成 | — | 现成 | 崩溃 | 崩溃 |
| `pg_search` | Rust，索引 | 现成 | 现成 | — | 出错 ³ | 崩溃 | 崩溃 |
| `pg_graphql` | Rust | 现成 | 现成 | — | 现成 | 现成 | 现成 |
| `pgs3` | Rust，后台进程 | 现成 | 现成 | — | 现成 | 现成 | 现成 |
{.wide}

"现成""重编""改源码"分别对应上面的三档。"崩溃""出错"表示现成包不能用，尚未重编确认是第二档还是第三档；"—"表示没有测。

1. 现成包段错误；重编时与 Babelfish 导出的 `check_log_statement` 重名，改名后通过。
2. 现成包缺一个 18.6 才有的符号，Percona 基于 18.4，是小版本差异，不是 Percona 补丁的问题；重编后通过。
3. Babelfish 改变了节点编号，`T_OidList` 从 472 变成 473；重编没有做。

**结论：**

- 协议钩子与 Percona 补丁是第一档。
- Babelfish 多数是第一档，但节点编号变化让"没撞上"不等于安全，按第二档对待。
- OrioleDB 及含它的合并底座落在第二、三档，原因见 [D7](/docs/design/orioledb/)。

## 代价 {#consequences}

- **第一档只覆盖 ABI。** 加载 `pg_tde` 后，自己建存储的表访问方法会因为传统接口被禁用而失败，见 [D5](/docs/design/tde/#consequences)。上表的测试都**没有**预加载 `pg_tde`。
- **样本小。** 只测了 11 个扩展；Pigsty 仓库有 575 个。每次发布的回归应逐步扩大样本。
- **只是冒烟。** 冒烟测试只证明代表性操作能跑，不代表扩展自带的回归测试能通过。
- **工具链要求另算。** VectorChord 重编需要 GCC 14 和 libclang，属于工具链要求，与内核无关。

## 未决 {#open}

- 生态回归接入 CI 的方式，以及样本从 11 个扩大到多少。
- 跨协议使用扩展能力还完全没有测过：MySQL 或 TDS 客户端能否读写 geometry、vector，能否访问 Citus 分布式表和 TimescaleDB 超表。见[验证状态](/docs/intro/status/#unverified)。
- `pg_tde` 加载时核心扩展集的表现，需要单独一轮测试。
