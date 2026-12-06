---
title: pg_tde 需要的内核补丁与上游前景
date: 2026-11-07
description: 逐块拆解 pg_tde 所需的约 650 行 Percona 内核补丁、上游 Commitfest 与邮件列表演进历史，以及对 Mimus 在 PostgreSQL 18、19 与 20 上的影响。
author: PGSTY
tags: [kernel, encryption, roadmap]
---

Percona 的 `pg_tde` 扩展为 PostgreSQL 堆表、索引与预写日志（WAL）提供透明数据加密（TDE）。早期不依赖内核补丁的社区兼容模式（`tde_heap_basic`，只加密堆表、不加密索引）已于 2025 年 3 月因安全风险与性能问题弃用，并在 `pg_tde` 2.2.x 源码中移除。因此在 PostgreSQL 18 上运行 `pg_tde`，必须带上 Percona Server for PostgreSQL（`PSP_REL_18_STABLE`）维护的内核补丁集。

2026-11-07，我们将这套补丁与官方 PostgreSQL 18.4、PostgreSQL `19rc1` 及 PostgreSQL 20 `master` 做了源码核对，并梳理了 `pgsql-hackers` 与 Commitfest 上的全部相关讨论。本文记录调研结果及对 Mimus 内核的决策（当前技术规范见 [pg_tde 存储层补丁](/docs/reference/patches/tde/)）。

> [!NOTE] 事实与推断标记约定
> 本文默认陈述**有出处的事实**（附提交号或邮件列表链接）；基于事实作出的判断显式标为**【推断】**；检索过邮件存档与 Commitfest 但未找到原始出处的项目标为**未找到**。

## 约 650 行内核补丁的四块结构 {#four-parts}

将 Percona Server for PostgreSQL `release-18.4.2`（提交 `be009d6`）与官方 PostgreSQL 18.4 逐文件比对，并对照 [`PSP_REL_18_STABLE`](https://github.com/percona/postgres/commits/PSP_REL_18_STABLE)（在 `release-18.6.1` 提交 `19c3033d` 中跟进到 18.6）与 [`PSP_REL_19_STABLE`](https://github.com/percona/postgres/commits/PSP_REL_19_STABLE)（2026-10-14 变基到 `19rc1`）上的 20 个 Percona 提交：内核 `src/` 下共修改 35 个文件（`+650/−252` 行），另有构建脚本、6 个 `contrib` 模块与测试期望输出。（注：`src/include/libpq/libpq-be.h` 并非 Percona 所改，那 1 行改动属于 Mimus 的[协议钩子](/docs/reference/patches/mysql/)。）

| 类别 | `src/` 下的内核改动 | `pg_tde` 2.2.2 的使用方式 | 原版补丁 ABI 影响（`abidiff`） | Percona 提交（`PSP_REL_18_STABLE`） |
| --- | --- | --- | --- | --- |
| **1. 可扩展 `smgr` 注册** | 将 `f_smgr` 从 `smgr.c` 移至 `storage/smgr.h` 并加 `name`；把静态数组 `smgrsw[]` 改为在 `shared_preload_libraries` 阶段调用的 `smgr_register(const f_smgr *, Size smgrrelation_size)`；新增 `SMgrId`（`uint8`）与全局 `storage_manager_id`；将 `md_num_open_segs` 与 `md_seg_fds` 从 `SMgrRelationData` 移至 `md.c` 内部的 `MdSMgrRelationData`；启动时调用 `register_builtin_dynamic_managers()` | 注册名为 `tde` 的存储管理器（`RegisterStorageMgr`），将 `storage_manager_id` 全局覆盖为自己，在 `extend`、`writev`、`readv`、`startreadv`、`create` 与 `unlink` 处加解密。仅支持单例自定义 `smgr`（若已有其他 `smgr` 则 `FATAL`） | **1 处结构体布局变化**：`SMgrRelationData` 删去尾部 `md` 私有字段并将 `smgr_which` 由 `int` 改为 `uint8`（前部公共字段偏移不变，`pincount` 与 `node` 偏移改变） | `6469142723`、`c8317c82a1`、`937fca1f3c`、`b476c8b8af` |
| **2. 建表时的加密上下文** | 给 `mdcreate()`、`f_smgr.smgr_create` 与 `heap_create()` 增加旧 `RelFileLocator` 参数；新增 `smgrcreate_percona()`、`RelationCreateStoragePercona()` 与 `index_create_percona()`；更新内核约 20 处调用点；保留 `RelationCreateStorage()`、`smgrcreate()` 与 `index_create()` 作为包装函数，由 `percona_allow_upstream_smgr_api` 守卫 | `tde_mdcreate()` 在创建 main fork 时决定是否生成密钥：处于 `pg_tde` 的 `ProcessUtility_hook` 与 `ddl_command_start` 事件触发器捕获到的 DDL 内时为 `ENCRYPT` 或 `PLAIN`；处于 `VACUUM FULL`、`CLUSTER`、`TRUNCATE`、`SET TABLESPACE`、`REINDEX CONCURRENTLY` 等内部重写操作时为 `RETAIN`，继承旧 `RelFileLocator` 的加密状态。加载 `pg_tde` 后将守卫置为 `false` | **2 处函数签名变化**：`heap_create()` 与 `mdcreate()` 原地改签名。**运行期行为变化**：加载 `pg_tde` 后调用旧包装函数的扩展会报 `ERROR`（影响 TimescaleDB、Citus 列存与未打补丁的 OrioleDB） | `c204e46359`、`9bd71a588a`、`9c0ac6d6cf`（`PERCONA_API_VERSION = 3`） |
| **3. 可扩展 AIO 完成回调** | 将 `aio_handle_cbs[]` 由 `const` 改为可写，固定上限 `PGAIO_HCB_MAX = 15`（内置 4 个，扩展可用 11 个）；新增 `pgaio_io_register_callback_entry(cb, name)`；去掉 `aio_md_readv_cb` 的 `const`；导出 `md_readv_complete()` | PostgreSQL 18 读路径大多走 AIO（`smgr_startreadv`）。`tde_mdstartreadv()` 将密钥写入按 I/O handle 编号的共享内存数组并注册 `PGAIO_HCB_TDE_READV`；`tde_readv_complete()` 在 `md` 回调之后、缓冲区管理器回调之前解密页面 | 无函数签名或结构体布局变化（`aio_md_readv_cb` 仅去掉 `const`） | `2324a66872`、`2a839c1a45` |
| **4. WAL 段读写钩子（`XLogSmgr`）** | 新增 `access/xlog_smgr.h`，定义 `XLogSmgr { seg_read, seg_write }`、全局指针 `xlog_smgr` 与 `SetXLogSmgr()`；将 `XLogWrite`、`XLogFileCopy`、`WALRead`、`XLogPageRead` 与 `XLogWalRcvWrite` 5 处读写改为经过 `xlog_smgr` | `pg_tde_xlog_smgr.c` 用 `SetXLogSmgr()` 在 WAL 段落盘和读取时按页加解密（含 `pg_tde_archive_decrypt` 与 `pg_tde_restore_encrypt`）。密钥事件 WAL 记录则使用 PostgreSQL 15 起自带的 `RegisterCustomRmgr()`（`5c279a6d35`），无需内核补丁 | 纯新增 | `9f59910142` |
| **5. 版本守卫与 `contrib` 检查** | 新增 `PERCONA_API_VERSION` 与 `check_percona_api_version()`；将 6 个 `contrib` 模块（`amcheck`、`pageinspect`、`pg_surgery`、`pgrowlocks`、`pgstattuple`）中的 `relam == HEAP_TABLE_AM_OID` 改为 `rd_tableam == GetHeapamTableAmRoutine()` | 阻止 `pg_tde` 在不匹配的内核上加载，并让标准诊断工具支持 `tde_heap` 表 | 纯新增 | `6a7608d7ca`、`e10d4168c6`、`85dbb5d11d`、`03d9d932f7`、`1d44de57fe`、`19c3033dc4` |
{.wide}

### Percona 分支与上游 Commitfest #5616 的关系 {#cf5616-relation}

上游 [Commitfest #5616: Extensible storage manager API](https://commitfest.postgresql.org/patch/5616)（Percona 的 Zsolt Parragi 于 [2026-02-04](https://www.postgresql.org/message-id/CAN4CZFMRgQAy+6sDfgx0oFc+JEzL2TqCiM0Ns-Z0zmrbBwss=w@mail.gmail.com) 提交 v6）包含 6 个补丁：`0001`（暴露 `f_smgr` 及全局覆盖）、`0002`（`checkpoint_create_hook`）、`0003`（`fsync_checker` 测试模块）、`0004`（`mdcreate` 传入旧 `RelFileLocator`）、`0005`（`smgr_chain` GUC 与链式调用）与 `0006`（可扩展 AIO 回调）。

**【推断】**（按补丁文件名与提交标题对应，未逐行比对 v6 内容）：第 1、3 块以及第 2 块的 `mdcreate` 部分与 CF #5616 同源；而第 2 块中约 20 处 `heap_create` / `index_create` 传参、PG-2470（`PERCONA_API_VERSION = 3`）兼容包装以及第 4 块 `XLogSmgr` WAL 钩子仅存在于 Percona 自己的分支中，从未提交给上游；反过来，上游 v6 中的 `smgr_chain` 与 `checkpoint_create_hook` 也没有进入 Percona 发行分支。

## 上游 TDE 与可扩展 smgr 的十年讨论时间线 {#timeline}

围绕数据加密，PostgreSQL 社区长期存在两条技术路线：在核心内直接实现 TDE，或者开放存储层扩展点让扩展实现 TDE。

### 核心内置 TDE 的历次尝试（2016–2025） {#core-tde-history}

- **2016–2019**：Ants Aasma（Cybertec）于 2016 年提交首个集群级 AES-XTS 加密补丁（[线程](https://www.postgresql.org/message-id/flat/CA%2BCSw_tb3bk5i7if6inZFc3yyf%2B9HEVNTy51QFBoeUk7UE_V%3Dw%40mail.gmail.com)）。Moon Insung（NTT）与 Masahiko Sawada 于 2018 年 5 月提出表级 TDE 与 KMS 方案（[线程](https://www.postgresql.org/message-id/031401d3f41d%245c70ed90%241552c8b0%24%40lab.ntt.co.jp)），随后 Sawada 与 Antonin Houska 在 2019 年分别给出缓冲区加密原型与 Cybertec 分支（[补丁](https://www.postgresql.org/message-id/CAD21AoBjrbxvaMpTApX1cEsO%3D8N%3Dnc2xVZPB0d9e-VjJ%3DYaRnw%40mail.gmail.com)、[wiki](https://wiki.postgresql.org/wiki/Transparent_Data_Encryption)）。
- **2020 年 12 月内部 KMS 合入与回退**：Bruce Momjian 于 2020-12-25 合入内部密钥管理补丁（[`978f869b99`](https://github.com/postgres/postgres/commit/978f869b992f9fca343e99d6fdb71073c76e869a)），在 Tom Lane 与 Michael Paquier 指出问题及缺少测试后，两天后于 [`3187ef7c46`](https://github.com/postgres/postgres/commit/3187ef7c46c5b884267a88f2d6119c9a05f1bbba) 回退（[线程](https://www.postgresql.org/message-id/flat/CA+fd4k7q5o6Nc_AaX6BcYM9yqTbC6_pnH-6nSD=54Zp6NBQTCQ@mail.gmail.com)）。2021 年 1 月，Momjian 表示社区缺乏共识并停止推进该功能（[线程](https://www.postgresql.org/message-id/flat/2545980.1611847051%40sss.pgh.pa.us)）；最终只有小重构 `RelationIsPermanent()` 进入了 PostgreSQL 14（[`95d77149c5`](https://github.com/postgres/postgres/commit/95d77149c53545a74e0c84717cf8f925b8f6d632)）。
- **2021–2025**：Robert Haas 于 2021 年 5 月提出在页面特殊区存储显式 nonce（[线程](https://www.postgresql.org/message-id/CA+TgmoaD8wMN6i1mmuo+4ZNeGE3Hd57ys8uV8UZm7cneqy3W2g@mail.gmail.com)）。David Christensen（Crunchy Data）与 Stephen Frost 于 2022 年 10 月重启 KMS/TDE 补丁集（[线程](https://www.postgresql.org/message-id/CAOxo6XJh95xPOpvTxuP_kiGRs8eHcaNrmy3kkzWrzWxvyVkKkQ%40mail.gmail.com)）：[CF #3985](https://commitfest.postgresql.org/patch/3985/) 因后端堆加密补丁过大难以审阅于 2024 年 2 月退回（`Returned with feedback`），页尾预留空间补丁 [CF #3986](https://commitfest.postgresql.org/patch/3986/) 则于 2025 年 1 月停留在 `Waiting on Author`。

### 可扩展 smgr 提案演进（2021–2026） {#smgr-history}

- **2021–2024**：Anastasia Lubennikova 于 2021 年 6 月提出 `smgr` 钩子（[CF #3216](https://commitfest.postgresql.org/patch/3216)，[线程](https://www.postgresql.org/message-id/flat/CAP4vRV6JKXyFfEOf=n+v5RGsZywAQ3CTM8ESWvgq+S87Tmgx_g@mail.gmail.com)），因超过 6 个月无活动于 2022 年 3 月关闭。2023 年 6 月，Matthias van de Meent（Neon）提交注册式 API "SMGR hook Redux"（[CF #4428](https://commitfest.postgresql.org/patch/4428)，[线程](https://www.postgresql.org/message-id/flat/CAEze2WgMySu2suO_TLvFyGY3URa4mAx22WeoEicnK%3DPCNWEMrA%40mail.gmail.com)），连续挪动 6 个 Commitfest 后于 2024 年 10 月关闭。
- **2025–2026（[CF #5616](https://commitfest.postgresql.org/patch/5616)）**：Percona 的 Andreas Karlsson 于 2025 年 2–3 月提交 v3 与 v4（加入建表传旧 `RelFileLocator`），Zsolt Parragi 于 2026 年 1–2 月提交 v5 与 v6（[v6 邮件](https://www.postgresql.org/message-id/CAN4CZFMRgQAy+6sDfgx0oFc+JEzL2TqCiM0Ns-Z0zmrbBwss=w@mail.gmail.com)，加入可扩展 AIO 回调及第二个示例扩展 [`pg_smgrstat`](https://github.com/dutow/pg_smgrstat/)）。截至 2026-11-07，[#5616](https://commitfest.postgresql.org/patch/5616) 仍停留在已关闭的 `PG19-Final` Commitfest 中，状态为 `Needs review`，无 committer 或审阅者认领，CFBot 自 2026-03-09 起提示需要 rebase，且未被移入任何 PostgreSQL 20 Commitfest。

### 2025 年底至 2026 年的新动向 {#shift-2026}

- **2025 年 12 月存储 I/O 变换钩子 RFC**：Henson Choi 提议在 `md` 读写和 WAL 处增加 5 个变换钩子并占用 5 个 `pd_flags` 位（[线程](https://www.postgresql.org/message-id/flat/CAAAe_zCHNVKxETAWBZg3YWPdmXsf-G2OcQtQOYQn4AeZaES4tQ%40mail.gmail.com)）。[Zsolt Parragi 在 2025-12-30 的回复](https://www.postgresql.org/message-id/CAN4CZFOeN-2nWNoz5zezDU_ko4d7i8g13Ypaqp=iNurmSNcZVA@mail.gmail.com)中指出表数据与 WAL 应分开讨论，提到 `smgr` 补丁自 2023 年起已被 Neon、Nile 与 Percona 至少三家用于生产，并坦言 Percona 迟迟未在邮件列表发起 WAL 钩子讨论，是因为对自家方案直接进核心没有把握。
- **2026 年 5 月 PGConf.dev 专场**：Percona、EDB 与 Cybertec 联合举办 "Stop Debating, Start Implementing: Unifying TDE Efforts for Postgres" 讨论会（[Highgo 会后记录](https://www.highgo.ca/2026/05/26/pgconf-dev-2026-why-it-remains-my-favorite-postgresql-conference/)、[IvorySQL 记录](https://ivorysql.org/news/pgconf-dev-2026-recap)），讨论认证加密、WAL 加密、密钥管理及 LSN 作 IV 的顾虑。
- **2026 年 7 月 WAL 加密基准测试**：Zsolt Parragi 于 [2026-07-16](https://www.postgresql.org/message-id/CAN4CZFN7bm+D1kDEYs=-WDNX=yatTNP=JDyPGfjWAKgeMT-TXQ@mail.gmail.com)（及 [2026-07-20 补测](https://www.postgresql.org/message-id/CAN4CZFM8tN17W+RsdVZp3opCdVXMA0oSrqZvK=Qq28xTJ7rgOQ@mail.gmail.com)）对比了 AES-CTR-256 下“WAL 页级加密”与“逐记录加密”：页级加密在持 WAL 写锁的临界区内执行，重度写入负载下最多慢约 20%（恢复与追赶时 CPU 高约 20%），而逐记录加密与 `master` 基本无差；他同时表示将在几周内提交**基于逐记录加密的核心内置 TDE 方案**。**未找到**：截至 2026-11-07，在 `pgsql-hackers` 存档及 `PG20-3`、`PG20-4` Commitfest 列表中均未检索到该提案。

**【推断】**：Percona 的路线在 2026 年中出现了转向——从“只在核心开扩展点、把 TDE 留在扩展里”，转为同时参与设计核心内置 TDE（至少 WAL 部分）。一旦核心内置 WAL 加密走通，`pg_tde` 的 `XLogSmgr` 钩子将被核心功能取代，而非作为扩展接口合入上游。

## Committer 具体意见与上游合入前提 {#committers}

在截至 2026-11-07 查到的讨论中，PostgreSQL committer 的直接技术意见包括：

- **Andres Freund**：于 [2023-07-01](https://www.postgresql.org/message-id/flat/CAEze2WgMySu2suO_TLvFyGY3URa4mAx22WeoEicnK%3DPCNWEMrA%40mail.gmail.com) 给出了可扩展 `smgr` 线程中唯一一条 committer 直接审阅意见，提出四点：注册不应放在 `PostmasterMain()`，建议放入 `BaseInit()`；不希望给 `smgrsw[]` 增加一层指针间接寻址，宁可采用固定上限的静态表；质疑注册代码中的 `pg_compiler_barrier()`；询问为何在每个条目里保存全局计算的 `smgrrelation_size`。在 PostgreSQL 18 的 AIO 核心提交（[`da7226993f`](https://github.com/postgres/postgres/commit/da7226993fd4b73d8b40abb7167d124eada97f2e)、[`50cb7505b3`](https://github.com/postgres/postgres/commit/50cb7505b3010736b9a7922e903931534785f3aa)）中，他在 `aio.h` 注释里写明：只要解决 `EXEC_BACKEND` 下各子进程按相同顺序重新登记回调的问题，AIO 回调表即可开放给扩展；同时完成回调中严禁分配内存或发起新 I/O。
- **Tomas Vondra**：于 [2025-12-28 与 12-30](https://www.postgresql.org/message-id/flat/CAAAe_zCHNVKxETAWBZg3YWPdmXsf-G2OcQtQOYQn4AeZaES4tQ%40mail.gmail.com) 明确反对给扩展预留 `pd_flags` 位，对需要永久维护的零散 I/O 钩子持怀疑态度，主张“如果现有 `smgr` 不够灵活，应当改进 `smgr` 本身”。
- **Bruce Momjian、Tom Lane 与 Robert Haas**：Momjian 在 [2026 年 4 月](https://www.postgresql.org/message-id/flat/ad9UXNBE0uMQmmpd@pureos)回复用户时指出 `pg_tde` 依赖打补丁的开源分支。**未找到**：在两个可扩展 `smgr` 线程中均未找到 Heikki Linnakangas、Robert Haas 或 Tom Lane 的直接发言；[pgEdge 2026 年 5 月文章](https://www.pgedge.com/blog/why-postgres-lacks-transparent-data-encryption)转引的 Tom Lane 2020 年关于出口管制的表述也未在原始线程中核实。

**【推断】**：综合上述反馈，上游接受“可扩展 `smgr`”（[#5616](https://commitfest.postgresql.org/patch/5616)）大致需要六个前提：(1) 有存储/AIO 方向的 committer 认领；(2) 回应固定上限静态表与 `BaseInit()` 注册时机问题；(3) 妥善处理 redo 阶段选择 `smgr` 的问题（v6 用全局覆盖与 `smgr_chain` 绕开了恢复期查系统缓存）；(4) 证明有 TDE 之外的真实用户（Neon、Nile、Percona、`pg_smgrstat`）；(5) 满足 AIO 与 `EXEC_BACKEND` 约束；(6) 持续 rebase 并保持 CFBot 通过。

## PostgreSQL 19、20 与 21+ 前景判断及 Mimus 决策 {#outlook}

### 各大版本前景判断 {#release-outlook}

- **PostgreSQL 19（事实：确定没有）**：`19rc1` 已于 2026-10-15 发布，`PG19-Final` 已于 2026 年 4 月关闭。核对 `19rc1` 源码可知，`smgr.h`、`md.h`、`catalog/storage.h`、`catalog/heap.h` 与 `storage/aio.h` 相对 18.4 只改了版权年份，`smgrsw[]` 仍是 `static const`，`xlog.c` 仍直接调用 `pg_pwrite()`，发行说明 `release-19.sgml` 中只有两条 AIO 调优提交（[`a9ee668817`](https://github.com/postgres/postgres/commit/a9ee66881744d67193b56964b8398e5f8313e85)、[`d1c01b79d4`](https://github.com/postgres/postgres/commit/d1c01b79d4ae90e52bf9db9c05c9de17b7313e85)）。详见 [PostgreSQL 19](/docs/reference/patches/base/)。
- **PostgreSQL 20（【推断】：在 2027 年 4 月功能冻结前整体合入可能性低）**：截至 2026-11-04，`master` 分支没有任何可扩展 `smgr` 或 AIO 回调扩展提交，`PG20-3` 与 `PG20-4` Commitfest 列表中也没有 `smgr` 或 TDE 条目（仅有相邻的 [CF #6689: Extensible sync handler registration](https://commitfest.postgresql.org/patch/6689/)）。

| 模块 | PG 20 合入可能性（**【推断】**） | 依据 |
| --- | --- | --- |
| 1. `smgr` 注册（[#5616](https://commitfest.postgresql.org/patch/5616) `0001`） | **低** | 历时 5 年、3 个 CF 条目未进；无 committer 认领；CFBot 失败逾 7 个月且未移入 PG 20 |
| 3. AIO 回调注册（`v6-0006`） | **低到中** | 改动仅约 20 行且符合 `aio.h` 注释设想，但缺乏脱离 `smgr` 注册单独合入的理由 |
| 2. 建表传入旧 `RelFileLocator`（`v6-0004` + `#156`） | **低** | 纯 TDE 表重写需求，且触及 `heap_create` / `index_create` 签名 |
| 4. `XLogSmgr` WAL 段读写钩子 | **很低** | 从未提交；Percona 2026 年 7 月基准倾向改成核心内逐记录加密 |
| 核心内置完整 TDE | **很低（PG 20）** | 截至 2026-11-07 尚无补丁上邮件列表；多方达成设计共识需要多个大版本周期 |
{.wide}

- **PostgreSQL 21 及以后（【推断】）**：社区可能走向**核心内置 TDE**（以逐记录 WAL 加密取代 `XLogSmgr`，但将来需要把 `pg_tde` 加密数据迁移到核心 TDE），也可能合入**可扩展存储接口**（[#5616](https://commitfest.postgresql.org/patch/5616)，让 Mimus 的补丁逐步变薄）。两条路线在 2027 年前都难有定论。

### Mimus 底座的实施方案 {#mimus-plan}

等待上游会无限期推迟透明加密能力，而自带 Percona 这套约 650 行的补丁每个小版本仅需约 1–2 人日维护（粗略估计，非排期承诺），且与 Mimus 协议钩子 **0 冲突**。因此 Mimus 1 在 PostgreSQL 18 与 19（以及大概率 PostgreSQL 20）中直接自带该补丁集，并按功能拆为 `smgr-registry`、`smgr-create-context`、`aio-callback-registry` 与 `wal-io-hook` 四个独立补丁文件，以便随上游演进逐块替换或撤除。

此外，基于 2026-11-07 的源码分析（**【推断】/ 设计判断，尚未做原型验证**），Mimus 1 可将 Percona 补丁的 3 处 `abidiff` 变化改写为**零 ABI 变化**，从而保持与 PGDG 现成扩展包的完全二进制兼容（详见 [pg_tde 存储层补丁](/docs/reference/patches/tde/#add-only)与 [ABI 兼容性](/docs/guides/extensions/#abi)）：

1. **`SMgrRelationData` 布局**：原位保留 `md` 字段与 `int smgr_which`，将各自定义 `smgr` 的私有数据追加在 `SMgrRelationData` 末尾。
2. **`mdcreate()` 与 `heap_create()` 签名**：恢复原有的三参数 `mdcreate()` 与原版 `heap_create()` 作为包装函数，新增带 `old_rlocator` 的 `mdcreate_ext()` 与 `heap_create_ext()`（与 Percona 对 `index_create()` / `index_create_percona()` 已采用的做法一致）。
3. **`*_percona` 符号与运行期守卫**：保留 `RelationCreateStoragePercona`、`smgrcreate_percona`、`index_create_percona` 与 `percona_api_version` 导出符号供 `pg_tde` 加载，并在文档中写明启用 `pg_tde` 时 `percona_allow_upstream_smgr_api` 对旧接口调用方的限制。
