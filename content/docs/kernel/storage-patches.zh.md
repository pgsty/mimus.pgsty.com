---
title: "pg_tde 存储层补丁"
description: "pg_tde 需要的四块内核改动、进入上游的前景，以及 Mimus 如何携带它们。"
weight: 20
icon: fa-solid fa-shield-halved
---

Percona 的 `pg_tde` 扩展为 heap 表、索引和 WAL 提供透明数据加密（TDE）。早期不依赖内核补丁的社区版模式（`tde_heap_basic`，不对索引加密）已于 2025 年 3 月因安全与性能原因弃用，并从 `pg_tde` 2.2.x 源码中移除；现在的 `pg_tde` 必须依赖 Percona Server for PostgreSQL（`PSP_REL_18_STABLE` 与 `PSP_REL_19_STABLE`）维护的一组存储层内核补丁。

## 四块内核改动 {#four-parts}

对照官方 PostgreSQL 18.4 与 Percona `release-18.4.2`（提交 `be009d6`）以及 [`PSP_REL_18_STABLE`](https://github.com/percona/postgres/commits/PSP_REL_18_STABLE) 上的 20 个 Percona 提交，`src/` 下的内核改动涉及 35 个文件（+650/−252 行），另有构建脚本、6 个 `contrib` 模块与测试期望输出。注：`src/include/libpq/libpq-be.h` 不是 Percona 修改的文件，那一处 1 行改动属于 Mimus 的[协议钩子](/docs/kernel/protocol-hook/)。

| 部分 | 内核改动 | `pg_tde` 如何使用 | ABI 影响（原版 Percona 补丁） |
| --- | --- | --- | --- |
| **1. 可扩展 `smgr` 注册** | 把 `f_smgr` 从 `smgr.c` 移到 `storage/smgr.h`；把静态数组 `smgrsw[]` 改为在 `shared_preload_libraries` 阶段注册的 `smgr_register(const f_smgr *, Size smgrrelation_size)`；新增 `SMgrId`（`uint8`）和全局 `storage_manager_id`；把 `md` 私有字段（`md_num_open_segs`、`md_seg_fds`）从 `SMgrRelationData` 移入 `md.c` 内部的 `MdSMgrRelationData`；启动时调用 `register_builtin_dynamic_managers()` | `pg_tde` 注册名为 `tde` 的存储管理器（`RegisterStorageMgr`），把 `storage_manager_id` 全局覆盖为自己，在 `extend`、`writev`、`readv`、`startreadv`、`create`、`unlink` 处加解密或管理密钥，其余文件操作转发给 `md`。仅支持单个自定义 `smgr`，发现已有其他 `smgr` 时直接 `FATAL` | **结构体布局变化 1 处**：`SMgrRelationData` 删去尾部 `md` 私有字段，`smgr_which` 从 `int` 改为 `uint8`。`smgr_rlocator`、`smgr_targblock`、`smgr_cached_nblocks` 偏移不变，`pincount` 与 `node` 偏移改变 |
| **2. 建表时的加密上下文** | 给 `mdcreate()`、`f_smgr.smgr_create`、`heap_create()` 增加旧 `RelFileLocator` 参数；新增 `smgrcreate_percona()`、`RelationCreateStoragePercona()`、`index_create_percona()`；内核约 20 个调用点（`tablecmds.c`、`index.c`、`toasting.c`、`bufmgr.c`、`relcache.c`、redo 等）改走新接口。旧函数 `RelationCreateStorage()`、`smgrcreate()`、`index_create()` 保留为包装，受全局变量 `percona_allow_upstream_smgr_api` 控制 | `tde_mdcreate()` 在创建 main fork 时决定是否生成密钥：处于 `pg_tde` 捕获的 DDL（`ProcessUtility_hook` + 事件触发器）内时按 `ENCRYPT` 或 `PLAIN` 处理；处于 `VACUUM FULL`、`CLUSTER`、`TRUNCATE`、`SET TABLESPACE`、`REINDEX CONCURRENTLY` 等内部重写路径时默认走 `RETAIN`，继承旧 `RelFileLocator` 的加密状态。`pg_tde` 加载后把 `percona_allow_upstream_smgr_api` 置为 `false`，调用旧包装函数直接报 `ERROR` | **函数签名变化 2 处**：`heap_create()`、`mdcreate()` 原地改签名。**运行时行为变化**：加载 `pg_tde` 后，调用旧存储创建接口的扩展会报错（影响 TimescaleDB、Citus 列存与未修改的 OrioleDB） |
| **3. 可扩展 AIO 完成回调** | 把回调表 `aio_handle_cbs[]` 从 `const` 改为可写，容量固定为 `PGAIO_HCB_MAX = 15`（内置 4 个，扩展可用 11 个）；新增 `pgaio_io_register_callback_entry(cb, name)`；`aio_md_readv_cb` 去掉 `const`；导出 `md_readv_complete()`（`storage/aio.h`、`aio_callback.c`、`md.c`） | PostgreSQL 18 的读路径大多走异步 IO（`smgr_startreadv`）。`tde_mdstartreadv()` 把密钥放入按 IO 句柄编号的共享内存数组并登记 `PGAIO_HCB_TDE_READV`；`tde_readv_complete()` 在 `md` 回调之后、缓冲区管理器回调之前解密页面 | 无函数签名或结构体布局变化（`aio_md_readv_cb` 仅去掉 `const`） |
| **4. WAL 段读写钩子（`XLogSmgr`）** | 新增 `access/xlog_smgr.h`，定义 `XLogSmgr { seg_read, seg_write }`、全局指针 `xlog_smgr`（默认指向 `pg_pread` / `pg_pwrite`）与 `SetXLogSmgr()`；把 `XLogWrite`、`XLogFileCopy`、`WALRead`（`xlogreader.c`）、`XLogPageRead`（`xlogrecovery.c`）和 `XLogWalRcvWrite`（`walreceiver.c`）5 处读写改为经由该指针调用 | `pg_tde_xlog_smgr.c` 通过 `SetXLogSmgr()` 在 WAL 段落盘和读取时按页加解密（含归档与恢复工具 `pg_tde_archive_decrypt`、`pg_tde_restore_encrypt`）。密钥事件的 WAL 记录使用 PostgreSQL 15 起自带的自定义 WAL 资源管理器（`RegisterCustomRmgr()`），无需内核补丁 | 纯新增 |
| **5. 版本守卫与 `contrib` 检查** | 新增 `PERCONA_API_VERSION` 与 `check_percona_api_version()`；把 6 个 `contrib` 模块（`amcheck`、`pageinspect`、`pg_surgery`、`pgrowlocks`、`pgstattuple`）的 `relam == HEAP_TABLE_AM_OID` 改为 `rd_tableam == GetHeapamTableAmRoutine()` | 防止 `pg_tde` 加载到不匹配的内核，并让标准诊断工具支持检查 `tde_heap` 表 | 纯新增 |
{.wide}

## 上游历史与 Commitfest 状态 {#upstream}

上述四块改动均未合入上游 PostgreSQL 18、PostgreSQL 19rc1（2026-10-15）或 PostgreSQL 20 `master`（核对至 2026-11-04）。

- **可扩展 `smgr` 与 AIO 回调（[Commitfest #5616](https://commitfest.postgresql.org/patch/5616)）**：继 2021 年（[#3216](https://commitfest.postgresql.org/patch/3216)）与 2023 年（[#4428](https://commitfest.postgresql.org/patch/4428)，[SMGR hook Redux 线程](https://www.postgresql.org/message-id/flat/CAEze2WgMySu2suO_TLvFyGY3URa4mAx22WeoEicnK%3DPCNWEMrA%40mail.gmail.com)）的两轮提案后，Percona 的 Zsolt Parragi 于 [2026-02-04 提交了 v6 补丁集](https://www.postgresql.org/message-id/CAN4CZFMRgQAy+6sDfgx0oFc+JEzL2TqCiM0Ns-Z0zmrbBwss=w@mail.gmail.com)（[#5616: Extensible storage manager API](https://commitfest.postgresql.org/patch/5616)）。v6 共 6 个补丁，包含暴露 `f_smgr`、`checkpoint_create_hook`、`fsync_checker` 测试模块、`mdcreate` 传入旧 `RelFileLocator`、SMGR 链（`smgr_chain` GUC）与可扩展 AIO 回调。截至 2026-11-07，[#5616](https://commitfest.postgresql.org/patch/5616) 停留在已关闭的 `PG19-Final` Commitfest 中，状态为 `Needs review`，无 committer 或审阅者认领，CFBot 自 2026-03-09 起显示需要 rebase，且未被移入任何 PostgreSQL 20 Commitfest。
- **未提交上游的部分（`heap_create` 传参与 `XLogSmgr`）**：内核约 20 个调用点的 `heap_create` / `index_create` 旧文件位置传参、`PERCONA_API_VERSION = 3` 兼容包装以及 `XLogSmgr` WAL 钩子仅存在于 Percona 分支中，从未提交至 `pgsql-hackers`。在 [Storage I/O Transformation Hooks 线程](https://www.postgresql.org/message-id/flat/CAAAe_zCHNVKxETAWBZg3YWPdmXsf-G2OcQtQOYQn4AeZaES4tQ%40mail.gmail.com)的 [2025-12-30 回复](https://www.postgresql.org/message-id/CAN4CZFOeN-2nWNoz5zezDU_ko4d7i8g13Ypaqp=iNurmSNcZVA@mail.gmail.com)中，Zsolt Parragi 表示 Percona 迟迟未提议 WAL 钩子，是因为对段级钩子方案能否进入核心没有把握。
- **Committer 具体意见**：
  - [Andres Freund（2023-07-01）](https://www.postgresql.org/message-id/flat/CAEze2WgMySu2suO_TLvFyGY3URa4mAx22WeoEicnK%3DPCNWEMrA%40mail.gmail.com)在 `smgr` 注册线程中给出了唯一一条 committer 直接技术审阅：他不赞成给 `smgrsw[]` 增加一层指针间接寻址（倾向固定上限的静态表），建议把注册放在 `BaseInit()` 而非 `PostmasterMain()`，质疑 `pg_compiler_barrier()`，并询问为何在每个条目重复存放全局计算的 `smgrrelation_size`。在 PostgreSQL 18 的 AIO 核心提交（[`da7226993f`](https://github.com/postgres/postgres/commit/da7226993fd4b73d8b40abb7167d124eada97f2e)、[`50cb7505b3`](https://github.com/postgres/postgres/commit/50cb7505b3010736b9a7922e903931534785f3aa)）中，他在 `aio.h` 注释里指出：可扩展 AIO 回调在 `EXEC_BACKEND` 下要求每个子进程按相同顺序重新登记，且完成回调内不能分配内存或发起新 IO。
  - [Tomas Vondra（2025-12-28 / 12-30）](https://www.postgresql.org/message-id/flat/CAAAe_zCHNVKxETAWBZg3YWPdmXsf-G2OcQtQOYQn4AeZaES4tQ%40mail.gmail.com)反对为扩展预留 `pd_flags` 页标志位，主张若现有 `smgr` 不够灵活应直接改进 `smgr`，而非添加零散的 I/O 变换钩子。
- **核心内置 TDE 讨论（2016–2026）**：社区早期的核心 TDE 与 KMS 尝试——包括 2020 年 12 月合入 [`978f869b99`](https://github.com/postgres/postgres/commit/978f869b992f9fca343e99d6fdb71073c76e869a) 后两天即回退的 [`3187ef7c46`](https://github.com/postgres/postgres/commit/3187ef7c46c5b884267a88f2d6119c9a05f1bbba)，以及 Commitfest 条目 [#3985](https://commitfest.postgresql.org/patch/3985/) 和 [#3986](https://commitfest.postgresql.org/patch/3986/)——均因缺乏共识而搁置。2026 年 5 月，Percona、EDB 与 Cybertec 在 PGConf.dev 2026 上共同主持了统一核心 TDE 的讨论。随后在 [2026-07-16](https://www.postgresql.org/message-id/CAN4CZFN7bm+D1kDEYs=-WDNX=yatTNP=JDyPGfjWAKgeMT-TXQ@mail.gmail.com)（及 [2026-07-20 补测](https://www.postgresql.org/message-id/CAN4CZFM8tN17W+RsdVZp3opCdVXMA0oSrqZvK=Qq28xTJ7rgOQ@mail.gmail.com)），Zsolt Parragi 发布了 WAL 加密基准测试：页级加密因在持 WAL 写锁的临界区内执行，写密集负载下最多慢约 20%（恢复与追赶时 CPU 多约 20%），而逐记录加密与 `master` 基本无差；邮件表示计划提交**基于逐记录加密的核心 TDE 方案**。截至 2026-11-07，在 `pgsql-hackers` 存档及 PG 20 Commitfest（`PG20-3`、`PG20-4`）中均未检索到该提案。

## PostgreSQL 19、20 与 21+ 前景判断 {#outlook}

以下关于 PostgreSQL 19 与现有代码库的陈述为核实后的事实；关于 PostgreSQL 20 与 21+ 的判断是根据截至 2026-11-07 的邮件列表与 Commitfest 状态做出的**推断**。

- **PostgreSQL 19（事实：确定没有）**：PostgreSQL `19rc1` 已于 2026-10-15 发布，`PG19-Final` 已于 2026 年 4 月关闭。`19rc1` 的 `smgr.h`、`md.h`、`catalog/storage.h`、`catalog/heap.h`、`storage/aio.h` 不含任何可扩展 `smgr` 或加密接口。Percona 已于 2026-10-14 在 [`PSP_REL_19_STABLE`](https://github.com/percona/postgres/commits/PSP_REL_19_STABLE) 分支将相同的 20 个提交原样 rebase 到 `19rc1`。
- **PostgreSQL 20（推断：在 2027 年 3 月底最后一次 Commitfest 前整体可能性低）**：

| 部分 | PG 20 可能性（推断） | 理由 | 进入主线的前提条件 |
| --- | --- | --- | --- |
| 1. `smgr` 注册（[#5616](https://commitfest.postgresql.org/patch/5616) `0001`） | **低** | 2021 年起历经 3 个 Commitfest 条目、5 年未进；无 committer 认领；CI 失败超 7 个月且未移入 PG 20；唯一一条 committer 意见持保留态度 | 重新 rebase 并移入 `PG20-3` / `PG20-4`；有存储或 AIO 方向的 committer 认领；回应固定上限静态表与 `BaseInit()` 注册时机等问题 |
| 3. AIO 回调注册（`v6-0006`） | **低到中** | 改动仅约 20 行，`aio.h` 注释已预留思路，但缺少脱离 `smgr` 单独进主线的理由 | 与第 1 部分绑定推进；处理 `EXEC_BACKEND` 下的回调重登记 |
| 2. 旧 `RelFileLocator` 传给 `smgr`（`v6-0004` + `#156`） | **低** | 纯 TDE 表重写需求，且牵涉 `heap_create` / `index_create` 签名 | 第 1 部分先进入主线，并证明对压缩、分层存储等其他 `smgr` 同样有用 |
| 4. `XLogSmgr` WAL 段读写钩子 | **很低** | 从未提交；Percona 2026 年 7 月的基准测试倾向改为在核心里做逐记录 WAL 加密；上游未来若让 WAL 写入走 AIO，段级 `pwrite` 钩子会过时 | 几乎不会以钩子形态合入；若社区就核心 WAL 加密达成共识，将被核心功能取代 |
| 核心内置完整 TDE | **很低（PG 20）** | 截至 2026-11-07 尚无补丁上邮件列表；密钥管理、临时文件、`pg_upgrade`、复制与威胁模型很难在一个大版本周期内达成共识 | 公开设计方案、分阶段补丁及 Percona / EDB / Cybertec 联合审阅 |
{.wide}

- **PostgreSQL 21 及以后（推断）**：社区可能走两条路之一——要么推进**核心内置 TDE**（先从逐记录 WAL 加密与密钥管理框架入手，届时 `XLogSmgr` 会被核心实现取代而非作为钩子保留，且将来需要处理从 `pg_tde` 到核心 TDE 的数据迁移），要么合入**可扩展存储接口**（[#5616](https://commitfest.postgresql.org/patch/5616)，让 TDE 继续留在扩展里，Mimus 自带的补丁逐步变薄）。两条路线在 2027 年之前都难见分晓。

**对 Mimus 的含义**：至少 PostgreSQL 18、PostgreSQL 19 两代 Mimus 底座必须自带这套 Percona 存储层补丁，PostgreSQL 20 大概率仍要自带。由于补丁仅约 650 行、与协议钩子零冲突、且从 18.6.1 到 `19rc1` 可原样平移，直接跟踪 `PSP_REL_18_STABLE` 与 `PSP_REL_19_STABLE` 每个小版本的维护工作量粗估约 1–2 人日（粗估，非承诺）。

## Mimus 1 的只加不改改写方案 {#add-only}

Percona 原版补丁在 `abidiff` 下有 1 处结构体布局变化（`SMgrRelationData`）和 2 处函数签名变化（`heap_create`、`mdcreate`）。根据 2026-11-07 的源码核对，Mimus 1 可按以下方案将 `abidiff` 变化降为 **0**（设计判断，尚未做原型验证）：

| 改动项 | Percona 18.4.2 / 18.6.1 现状 | Mimus 1 只加不改改写方案 | 改后对现成扩展的 ABI | 工作量粗估（估算） |
| --- | --- | --- | --- | --- |
| `SMgrRelationData` 布局 | 删去 `md_num_open_segs` 与 `md_seg_fds`；`smgr_which` 由 `int` 改为 `uint8` | **保持原布局不动**：`md` 字段与 `int smgr_which` 原位保留，各自定义 `smgr` 的私有数据追加在 `SMgrRelationData` 末尾（哈希表 `entrysize` 仍取各 `smgr` 声明的最大值）；同步调整 `pg_tde` 的 `TDESMgrRelation` 去掉重复复制的 `md` 字段 | 零布局变化 | 小（`pg_tde` 本就随底座编译） |
| `mdcreate()` | 原地改签名 | 恢复 `mdcreate(reln, forknum, isRedo)` 作为包装，新增 `mdcreate_ext(relold, reln, forknum, isRedo)`；`f_smgr.smgr_create` 保留带 `relold` 的签名（`f_smgr` 是新公开类型，不影响旧 ABI） | 零签名变化 | 几小时 |
| `heap_create()` | 原地增加 `old_rlocator` 参数 | 恢复旧 `heap_create()` 签名作为包装，新增 `heap_create_ext(..., old_rlocator)`，照搬 Percona 对 `index_create()` / `index_create_percona()` 已采用的做法 | 零签名变化 | 几小时 |
| `*_percona` 函数与 `percona_api_version` | 新增导出符号；`version()` 含 Percona 字样 | 保留 `RelationCreateStoragePercona`、`smgrcreate_percona`、`index_create_percona` 与 `percona_api_version` 符号供 `pg_tde` 调用；`version()` 换成 Mimus 版本串 | 纯新增 | 极小 |
| `percona_allow_upstream_smgr_api` 守卫 | 加载 `pg_tde` 时调用旧存储接口报 `ERROR` | 对 ABI 无害；在兼容性文档中写明"同时加载 `pg_tde` 时 TimescaleDB、Citus 列存调旧接口会报错"，或在 `pg_tde` 侧将其改为可配置的 GUC 策略 | 零 ABI 变化（仅在加载 `pg_tde` 时有运行时约束） | 小 |
{.wide}

Mimus 将这套存储层改动拆分为 4 个独立补丁文件——`smgr-registry`、`smgr-create-context`、`aio-callback-registry` 和 `wal-io-hook`——分别跟踪各自的上游演进，便于将来按块替换或撤除。
