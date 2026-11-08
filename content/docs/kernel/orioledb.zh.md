---
title: "OrioleDB"
description: "为什么 OrioleDB 存储引擎保持独立 flavor，以及按只加不改改写需要多少工作。"
weight: 50
icon: fa-solid fa-database
---

OrioleDB 是一套用索引组织表、行级 undo 日志与提交序列号（`CommitSeqNo`，CSN）MVCC 替代 PostgreSQL 原生 heap 表和块级行标识（`ItemPointerData`，TID）的存储引擎。由于这些改动深入表访问方法（`TableAmRoutine`）、索引访问方法（`IndexAmRoutine`）、共享内存进程数组（`PGPROC`）与 WAL 记录格式，OrioleDB 的内核补丁同时破坏了核心扩展的二进制兼容与源码兼容。在 Mimus 中，OrioleDB 保持独立内核 flavor（即 Pigsty 中的 `oriole`），等待上游 PostgreSQL 吸收它所需的接口。

## 为什么保持独立 flavor {#why-separate}

相对于官方 PostgreSQL 18.6（`REL_18_6`，提交 `724edf9b`），OrioleDB 内核分支（`orioledb/postgres` 分支 `patches18`，提交 `cc8c1483`，触及 `src/` 的提交共 129 个）修改了 202 个非测试代码文件（+5,391/−1,496 行），新增 31 个钩子变量，改变 23 处结构体或枚举布局，并在 `abidiff` 下改变 11 个导出函数签名、删除 1 个函数（头文件与 `.c` 定义中参数个数变化的函数共 25 个）。

1. **现成扩展包崩溃**：OrioleDB 保留了 `$last_nodetag_no = 479`，未改变解析树节点编号，但在 `IndexAmRoutine`、`TableAmRoutine`、`IndexScanDescData` 与 `PGPROC` 中间插入了字段。2026-11-07（EL9 aarch64，`--enable-debug --enable-cassert`）实测中，PGDG 与 Pigsty 现成的 `pgvector`、VectorChord、`vchord_bm25`、`pg_search`、Citus、TimescaleDB 包在 OrioleDB 内核上全部崩溃（索引访问方法触发 `amoptions != NULL` 断言失败）。
2. **表访问方法与自定义索引扫描扩展重编失败**：针对 OrioleDB 头文件从源码重编可修复 `pgvector`，但 Citus 14.3（列存）、TimescaleDB 2.31（压缩）与 VectorChord（`vchord`）不改扩展源码就无法编译通过——OrioleDB 删除了 `tuple_insert_speculative`，修改了 `table_tuple_delete` 等回调签名，并把 `index_fetch_tuple` 的参数从 `ItemPointer` 改为 `Datum tupleid` 加 `is_rowid`。见[扩展兼容矩阵](/docs/kernel/extensions/)。
3. **无条件行为改动与 WAL 格式差异**：OrioleDB 新增代码中有约 40% 不受钩子控制，即使不预加载 `orioledb` 扩展也会生效：checkpointer 允许持锁、恢复进程不再因死锁被取消、`BackendType` 新增的 `system background worker` 使官方回归 `stats.out` 的 `pg_stat_io` 多出 8 行，且 `xl_running_xacts` 给 `RUNNING_XACTS` WAL 记录增加了 24 字节扩展段（导致物理复制与官方 `pg_waldump` 无法直接兼容）。

## 23 处结构体变化的三类处理方式 {#three-classes}

2026 年 11 月的 ABI 研究（在 EL9 aarch64 上用 `abidiff` 与官方 PostgreSQL 18.6 比对）将 OrioleDB 的 23 处结构体与枚举变化按"只加不改"的改写方式分为三类：

| 类别 | 涉及结构体 | 为什么破坏 ABI | 只加不改改法 | 难度 |
| --- | --- | --- | --- | --- |
| **甲：内核分配、扩展只读** | `IndexScanDescData`（中间插 2 个字段）、`TransamVariablesData`、`SnapBuild` 系列、`PgStat_*`（随 `BackendType` 变化）、`BackendType` 枚举 | 字段或枚举值插在中间，扩展按旧偏移读取后续字段时读错内存 | 新字段与新枚举值一律挪到末尾追加 | 低 |
| **乙：共享内存数组** | `PGPROC`（中间插 `lastCommittedCSN`）、`ReplicationSlot` | 扩展按编译时的 `sizeof(PGPROC)` 计算数组下标（如 `GetPGProcByNumber()`），即使把字段加在末尾也会导致后续元素全部错位 | 旁路数组：按 `procno` 或槽号另开一块共享内存存放新增字段 | 中 |
| **丙：扩展分配或填写的结构与改签名的接口** | `IndexAmRoutine`（中间插 5 个回调）、`TableAmRoutine`（中间插 6 个、删 1 个、多个回调改签名）、`ArchiveModuleCallbacks`、`RangeTblEntry.reftype`、`ResultRelInfo`、11 个改签名的导出函数 | 扩展按旧大小分配结构（如 `makeNode(IndexAmRoutine)`），内核读取新字段即越界；改签名的回调与函数导致旧代码无法编译或调用 | 原结构体与原函数一律不动：OrioleDB 在 `_PG_init()` 中按访问方法向旁路路由表登记 `IndexAmRoutineExt` / `TableAmRoutineExt`；新增 `*_ext` 函数；`reftype` 按关系的访问方法实时查询；执行器按表的访问方法分派 | 高（主要工作量所在） |
{.wide}

此外还有两处非扩展 ABI 问题需要一并处理：把 `xl_running_xacts` 的 24 字节扩展段改用 PostgreSQL 15 起支持的自定义 WAL 资源管理器（`RegisterCustomRmgr()`）由 OrioleDB 自己写记录；把 checkpointer 持锁等无条件行为改动放到钩子或 GUC 后面。

## 只加不改改写的工作量粗估 {#effort}

以下数字均来自 2026-11-07 的 ABI 分析，前提是执行者熟悉 OrioleDB 内部实现，属于**粗估而非排期承诺**，且尚未做代码原型验证：

- **等级 B（源码兼容）**：只处理丙类中的函数与回调签名（恢复旧函数与旧回调，新增 `*_ext` 版本），使 Citus、TimescaleDB 与 VectorChord 不改源码即可针对内核重编；甲、乙两类布局变化可保留。**粗估：2–4 人周。**
- **等级 A（二进制兼容）**：甲、乙、丙三类全部改写，使 PGDG 与 Pigsty 现成的 PG 18 扩展包直接加载可用。**粗估：2–3 人月。**
- **长期维护代价**：OrioleDB 的内核补丁以进入 PostgreSQL 上游大版本为目标（主线大版本允许改 API），因此上游自身没有动力维护 PG 18 的 ABI 兼容层。如果 OrioleDB 上游不接受这套等级 B / A 兼容层，Mimus 每次跟随 OrioleDB 发版都要重新移植一遍，形成长期分叉。

## 已在 OrioleDB 上验证的事项 {#verified}

以下编译与运行验证全部于 2026-11-07 在 EL9 aarch64（`--enable-debug --enable-cassert`）上完成：

- **OrioleDB 内核 + Mimus 协议钩子**：12 个文件的[协议钩子](/docs/kernel/protocol-hook/)打到 OrioleDB（基于 PostgreSQL 18.6 的 `patches18_4`）上 0 冲突。官方 PostgreSQL 回归 231/231 通过；OrioleDB 1.10.2 自带 `regresscheck` 失败 11/52，与不打协议补丁的基线逐行一致；OpenHalo `aux_mysql` 全套测试通过。
- **从 MySQL 使用 `ENGINE=OrioleDB`**：在 `aux_mysql` 中，`CREATE TABLE … ENGINE=OrioleDB` 自动映射为 `USING orioledb`。实测大小写不敏感排序规则（`_ci`）、唯一键、`ON DUPLICATE KEY UPDATE`、`AUTO_INCREMENT`、`ON UPDATE CURRENT_TIMESTAMP` 与事务均正常。限制：OrioleDB 不支持两阶段提交（MySQL XA 不可用），不支持 `ALTER TABLE … SET ACCESS METHOD orioledb`（只能在建表时指定引擎），`SERIALIZABLE` 隔离级别为降级实现，且要求数据库默认排序规则提供方为 `C`、`POSIX` 或 `ICU`（`initdb --locale-provider=icu`）。
- **在合并研究底座上与 `pg_tde` 共存**：
  - 同一张表只能选择 `orioledb` 或 `tde_heap` 之一，不能同时作用于一张表。
  - 将 OrioleDB 中 3 处建存储调用改为 `RelationCreateStoragePercona()` 后（见[统一底座研究](/docs/kernel/unified-base/#conflicts)中的冲突 R1），`orioledb` 与 `pg_tde` 可在同一实例和同一数据库中共存，单条查询可关联 `orioledb`、`tde_heap` 与 `heap` 三种表。
  - 开启 `pg_tde.wal_encrypt = on` 后，OrioleDB 写入 `pg_wal/` 的 WAL 记录同样被加密（实测扫描 `pg_wal/` 找不到特征明文，且 `immediate` 停库重启后三种表各 6,000 行数据完整恢复）。
  - 但 OrioleDB 不经过 PostgreSQL 的 `smgr` 存储管理器，而是通过自身的 `o_buffers` / `FileWrite` 直接读写文件。实测磁盘扫描确认：**即使启用了 `pg_tde`，`orioledb_data/` 下的表数据文件和 undo 文件仍然是明文**。若要加密 OrioleDB 数据文件，需要另行设计供存储引擎调用的页/文件加密与密钥管理接口。
