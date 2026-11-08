---
title: D7 OrioleDB：独立分支，或改写为只加不改
description: OrioleDB 的内核补丁是底座 ABI 破坏的主要来源；默认继续作为独立分支，也可以把补丁改写为源码兼容或二进制兼容。
weight: 70
icon: fa-solid fa-database
---

| 状态 | 日期 | 适用 |
| --- | --- | --- |
| 待定（暂为独立分支） | 2026-11-08 | Mimus 1 之后 |

## 背景 {#context}

把 Babelfish 和 IvorySQL 拿出去以后，底座里剩下的 ABI 破坏几乎全部来自 OrioleDB。OrioleDB 提供新的存储引擎：行标识不再是 TID，采用 undo 与 CSN 式的 MVCC，以及索引组织表。它由一组内核补丁加一个扩展组成。问题是：能不能让它和 TDE、TimescaleDB、Citus、pgvector、VectorChord 这些扩展在同一个底座上共存，而扩展不用改代码？

## 决定 {#decision}

暂不决定。在此之前，OrioleDB 保持 Pigsty 现有的独立分支形态。可选的两级改写：

| 等级 | 效果 | 对 OrioleDB 补丁要做的事 | 粗估 |
| --- | --- | --- | --- |
| B：源码兼容 | 扩展不改代码，针对底座重编即可 | 不删、不改已有函数和回调的签名；新能力用 `_ext` 新名字；执行器按表的访问方法分派，heap 走原路径 | 2–4 人周 |
| A：二进制兼容 | 现成扩展包直接可用 | 在 B 的基础上，按 [D4](/docs/design/add-only/#classes) 的三类规则处理全部结构体变化 | 2–3 人月 |

粗估的前提是做的人熟悉 OrioleDB 内部。

## 依据 {#evidence}

- **规模与 ABI。** 补丁 214 个文件，+5,568/−1,520 行（不含测试）。abidiff 报 23 处结构体变化、11 处函数签名变化、1 个函数删除。节点编号没有动，守卫保持 479。
- **问题出在"改"而不是"加"。**
  - `IndexAmRoutine` 中间插了 5 个回调，`TableAmRoutine` 中间插了 6 个、删了 1 个，多个回调改了签名（`ItemPointer` 换成 `Datum tupleid`）；
  - `PGPROC`、`ReplicationSlot`、`IndexScanDescData`、`RangeTblEntry` 都在中间插了字段；
  - `heap_delete`、`heap_update`、`simple_table_tuple_delete` 等函数改了参数。
- **现成扩展包实测**（2026-11-07）：
  - 崩溃：pgvector、VectorChord、`vchord_bm25`、`pg_search`、Citus、TimescaleDB。pgvector 与 VectorChord 的崩溃是 `IndexAmRoutine` 布局错位造成的（`amoptions != NULL` 断言）；
  - 通过：PostGIS、`pg_cron`、`pg_graphql`、`pgs3`、`orafce`。
- **重编实测：**
  - pgvector 重编后通过；
  - Citus 列存编译不过：`tuple_insert_speculative` 被删；
  - TimescaleDB 编译不过：`table_tuple_delete` 参数变了；
  - VectorChord 编译不过：`index_fetch_tuple` 签名变了。

  这正是等级 B 要解决的问题。
- **WAL 格式。** OrioleDB 改了 `xl_running_xacts` 记录，物理复制和 `pg_waldump` 与原生 PostgreSQL 不兼容。改法是用 PG 15 起支持的自定义 WAL 资源管理器，由 OrioleDB 写自己的记录。

## 考虑过的方案 {#options}

- **独立分支**（当前做法）：零额外工作；OrioleDB 用户不能使用依赖 heap 接口的扩展。
- **等级 B 改写**，并作为兼容层提给 OrioleDB 上游。旧接口保留、新接口另加，这让现有扩展生态能在 OrioleDB 内核上编译，对 OrioleDB 也有价值。
- **等级 A 改写。** 在 B 的基础上再处理全部结构体变化。
- **等上游 PostgreSQL 吸收 OrioleDB 需要的接口。** 时间不确定；而且主线每个大版本都允许改 API，即使吸收了，也不会自动带来同版本内的 ABI 兼容。

## 代价 {#consequences}

- **最大的长期成本是和 OrioleDB 上游分叉。** OrioleDB 的补丁以进入 PostgreSQL 主线为目标，它自己没有动力做同版本 ABI 兼容。如果上游不接受兼容层，每次 OrioleDB 发版都要重新移植。
- **共存不等于互通。** 即使达到等级 A，TimescaleDB 超表、Citus 分布式表、VectorChord 索引也只是能和 OrioleDB 表放在同一个库里；它们按 heap 表设计，不会自动支持建在 OrioleDB 表上。能不能在 OrioleDB 表上建向量索引，没有验证。
- **与 `pg_tde` 同时加载时**，OrioleDB 必须改用 Percona 的新建存储接口（研究中已改 3 处），见 [D5](/docs/design/tde/#consequences)。

## 未决 {#open}

- **是否投入改写，以及做到哪一级。** 最小的可行性验证：只改 `IndexAmRoutine` 一项，改成旁路登记，看现成的 pgvector 和 VectorChord 能不能在 OrioleDB 内核上跑通。这一步还没有做。
- **OrioleDB 上游是否接受兼容层：** 还没有接触。
