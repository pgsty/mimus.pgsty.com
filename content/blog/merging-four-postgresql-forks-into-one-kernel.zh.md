---
title: 把四个 PostgreSQL 分支合进一个内核
date: 2026-11-07
description: 为什么把 Percona pg_tde、OrioleDB、Babelfish 和 OpenHalo 合进同一个 PostgreSQL 18.6 内核很容易跑起来、运行期撞上了哪些跨分支冲突，以及为什么 ABI 兼容性决定了两阶段路线图。
author: PGSTY
tags: [kernel, design, roadmap]
---

多个 PostgreSQL 分支各自为服务端补齐了一项重磅能力：Percona Server for PostgreSQL 为 `pg_tde` 透明加密开放存储层钩子，OrioleDB 引入索引组织表与基于 undo 的 MVCC 存储引擎，Babelfish 提供 SQL Server 线协议与 T-SQL 兼容，OpenHalo 18 提供 MySQL 兼容，IvorySQL 提供 Oracle 兼容。如果每个分支都作为独立内核维护各自的发布周期与扩展构建矩阵，打包和运维成本都会成倍增加。

2026-11-07，我们在 PostgreSQL 18.6（`REL_18_6`，提交 `724edf9b`，Enterprise Linux 9 aarch64，`--enable-debug --enable-cassert` 构建）上做了一次实验：能否把这些补丁合进同一个 PostgreSQL 18.6 内核二进制里，什么都不预加载时就是原生 PostgreSQL，按需加载扩展即可开启对应能力？

实验给出了一个分水岭式的结论：**让其中四个分支在同一个实例里编译并跑通各自的测试并不难；难的是保住与 PostgreSQL 扩展生态的二进制兼容（ABI）。** “能跑起来”与“ABI 兼容”之间的区别，直接决定了 Mimus 分两步走的路线图。详见[统一底座研究](/docs/kernel/unified-base/)与 [ABI 兼容性](/docs/guides/extensions/#abi)。

## 哪些分支能进统一底座，为什么 IvorySQL 不行 {#five-forks}

我们首先对五个分支相对上游 PostgreSQL 18.6（`REL_18_6`，2026-08-11）的 `src/` 非测试代码与构建改动做了静态画像：

| 分支 / 补丁集 | PG 18.6 对应版本 | `src/` 非测试改动（代码 + 构建） | 新增钩子变量 | 结构体 / 枚举变化 | 函数签名变化¹ | 系统表 / 磁盘格式变化 | 受控新增行占比² |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 协议钩子（`aux_mysql`） | `pg18-protocol-hooks`（`c4b3cbe`） | 12 文件（2 新），`+357/−18` | 0（注册表） | 1（`ClientSocket`，内部） | 0 | 无 | 88% |
| Percona（`pg_tde` 2.2.1） | `release-18.6.1`（`19c3033d`） | 41 文件（3 新），`+689/−268` | 0（注册表） | 1（`SMgrRelationData`） | 2（`mdcreate`、`heap_create`） | 无（开启时加密 WAL） | 76% |
| OrioleDB（`1.10.2` / `b4f9683`） | `patches18`（`cc8c1483`） | 212 文件（3 新），`+5,901/−1,504` | 31 | 23 | 25 | `xl_running_xacts` 追加 24 字节；新 TOAST `vartag` | 60% |
| Babelfish 6.2 | `BABEL_6_2_STABLE__PG_18_6`（`6ba0d062`） | 268 文件（7 新），`+14,000/−721` | 143 | 31 | 10 | 无（新增 2 个内核 GUC） | 78% |
| IvorySQL 5.6 | `IvorySQL_5.6`（`74c405c9`） | 672 文件（98 新），`+122,216/−3,438` | 11 | 49 + 系统表行 | 1+ | 修改 `pg_attribute`、`pg_class`、`pg_proc`、`pg_control`；新增 3 张系统表；22 个 GUC | 38% |
{.wide}

¹ 头文件与 `.c` 定义中参数个数发生变化的函数数。² 新增代码块中受钩子指针或方言开关控制的比例上界。

前四家遵循相同的架构边界：功能主体都在可加载扩展中（`orioledb` 约 13.9 万行，`babelfish_extensions` 约 21.8 万行，`pg_tde` 约 1.2 万行，`aux_mysql` 约 8.3 万行 C 与 SQL），内核补丁只负责“开口子”，且都不修改 `catversion` 或系统表结构。

IvorySQL 5.6 则是典型的内核分叉。虽然它的 Oracle 解析器（`liboracle_parser.so`）与 `ivorysql_ora` 是模块化的，但它在 `pg_attribute`（`attisinvisible`）、`pg_class`（`relhasrowid`）与 `pg_proc`（3 列）中直接加列，新增 `pg_package`、`pg_package_body`、`pg_force_view` 三张系统表，修改 `pg_control`（`dbmode`、`casemode`），把 4.78 万行 PL/iSQL 直接编进内核树，并在 67 个内核文件中写入 314 处 `compatible_mode` / `DB_ORACLE` 判断（共修改 428 个既有文件）。将 IvorySQL 叠到统一树上会产生 45 个文件、71 处文本冲突，并迫使所有数据库实例绑定 IvorySQL 的系统表格式。因此 Mimus 将 IvorySQL 保持为独立内核 flavor（我们的 12 文件协议钩子打到 IvorySQL 上仅有 2 处上下文冲突），轻量 Oracle 函数兼容则使用 `orafce`。

## 代码合并：23 处文本冲突与 11 处隐藏运行期冲突 {#merging}

### 三方文本合并 {#text-merge}

在 PostgreSQL 18.6 上用 `git merge-tree --merge-base=REL_18_6` 将 Percona `release-18.6.1`、OrioleDB `patches18` 与 Babelfish 6.2 合成一棵树，只出现 **22 个文件、23 处文本冲突块**：

- **10 处相邻追加**：两边在同一位置新增互不相干的钩子变量、声明或结构体末尾字段（`heapam_visibility.c`、`xact.c`、`elog.c`、`transam.h`）。
- **7 处表达式合并**：例如 `heapam.c` 中 OrioleDB 将 `buffer` 改为值传递，而 Babelfish 给 `HeapTupleSatisfiesUpdate()` 增加 `relation` 参数；`heapam_handler.c` 与 `catalog/heap.c` 中 Percona 改调 `RelationCreateStoragePercona()`，而 Babelfish 将第 4 个参数改为 `!IsTsqlTableVariable(rel)`。
- **2 处常量撞车**：`dependency.h` 中 OrioleDB 的 `PERFORM_DELETION_OF_RELATION` 与 Babelfish 的 `PERFORM_DELETION_SKIP_ENR` 同时占用了下一个空闲位 `0x0040`（将 Babelfish 移至 `0x0080` 即可）。
- **2 处 AIO 回调注册块（`aio.h`、`aio_callback.c`）**：保留 OrioleDB 的扩展预留槽定义，让 Percona 的动态分配器从第一个扩展槽开始分配。

对于 MySQL，由于我们的 12 文件协议钩子与 Babelfish 各自新建了同名的 `protocol_extension.h` 与 `ProtocolExtensionConfig`（直接合并有 6 个文件 11 处冲突），合并树上的 `aux_mysql` 直接复用 Babelfish 的协议接口，外加 2 个文件（`+36/−5` 行）的小补丁（追加 `fn_parse_query` 与 `PROTOCOL_EXTENSION_FALLTHROUGH`）。

### git 发现不了的 11 处编译期与运行期冲突 {#hidden-conflicts}

有人会问：如果每个实例一次只开启一种模式，能不能省掉跨分支冲突？答案是不能——所有内核补丁都编进了同一个 `postgres` 二进制。静态扫描、编译（`--enable-debug --enable-cassert`）与实跑测试共挖出 **11 处 `git merge` 不报错的跨分支冲突**（修复共改动内核 `+30/−10` 行、OrioleDB `+22/−11` 行、Babelfish 扩展 `+17/−10` 行）：

| 编号 | 暴露阶段 | 现象 | 根因与处理 |
| --- | --- | --- | --- |
| `H1` | 静态扫描 | `trigger.c:6836` 编译报错 | OrioleDB 将 `afterTriggerAddEvent()` 参数由 3 个改为 5 个；Babelfish 在冲突块之外的复合触发器路径仍传 3 个参数（补传 `NULL, NULL`） |
| `C1` | 内核编译 | `trigger.c` 出现 4 条 `-Wint-conversion` 警告（GCC ≥ 14 下为编译错误） | OrioleDB 将触发器路径的 `tupleid` 从 `ItemPointer` 改为 `Datum`（支持 rowid），参数个数未变；Babelfish 新增的 `ExecIRDeleteTriggersTSQL` / `ExecIRUpdateTriggersTSQL` 仍按 `ItemPointer` 收发（改为 `Datum`） |
| `C2` | 扩展编译 | Babelfish 的 `forjson.c` 在 `-Werror` 下编译失败 | OrioleDB 在内核头文件 `tableam.h` 中定义了通用宏 `TABLE_SIZE`，与 `forjson.c` 的局部宏重名（改名 Babelfish 局部宏） |
| `R1` | 运行期（`pg_tde` + OrioleDB） | 加载 `pg_tde` 后，OrioleDB 建表报错拒绝传统 `RelationCreateStorage` | `pg_tde` 加载后置 `percona_allow_upstream_smgr_api = false` 禁用旧存储接口；将 OrioleDB 的 3 处调用改为 `RelationCreateStoragePercona()` |
| `R2` | 运行期（OrioleDB + Babelfish） | 默认引擎为 `orioledb` 时，T-SQL `CREATE TABLE` 报 `unrecognized SI message ID: -7` | Babelfish 的 `SIMessageIsForTempTable()` 枚举共享失效消息 ID，遇到未知值即报错；OrioleDB 新增了 `-7`、PG 18 新增了 `-6`（改为对 `-6` 和 `-7` 返回 `false`） |
| `R3` | 运行期（**仅加载 OrioleDB**） | **合并内核上所有 OrioleDB 表都删不掉（`missing entries in o_indices`），即使完全不加载 Babelfish 也复现** | Babelfish 内核补丁在 `RemoveRelations()` 中只要发现 `object_access_hook` 非空，就在删表前额外调用一次 `InvokeObjectDropHook`；OrioleDB 的删除钩子把它当成正式删除，提前清空了内部索引登记。内核新增专用 `pre_drop_relation_hook` 供 Babelfish 挂载 |
| `R4` | 运行期（OrioleDB + Babelfish） | T-SQL 批处理报错清理时触发断言崩溃 `Assert("DoLocalLockExist(&locktag)")` | Babelfish 对内存临时对象（`ENR`）故意不加锁；OrioleDB 的删除钩子断言所有关系都持有锁（将断言限定为仅检查 OrioleDB 表） |
| `R5` | 运行期（Babelfish + 非 heap 引擎） | 默认表访问方法设为 `tde_heap` 或 `orioledb` 时，T-SQL 表变量 `@t` 与 `#temp` 报 `OID 2601 in ENR` | Babelfish 的 `ENR` 内存目录仅支持 `heap` 表（**未修**；Babelfish 库的 `default_table_access_method` 必须保持 `heap`） |
| `R6` | 配置层 | 在 Babelfish 库执行 `CREATE EXTENSION pg_tde` 时函数落入 `information_schema_tsql` | 该 schema 位于 Babelfish `search_path` 首位（建扩展需显式写 `SCHEMA public`） |
| `R7` | 运行期（`aux_mysql` + `pg_tde`） | MySQL `ALTER TABLE … ENCRYPTION='Y'` 建出的 `tde_heap` 表磁盘文件为明文 | `aux_mysql` 用 `PROCESS_UTILITY_SUBCOMMAND` 执行内部 DDL，绕过了 `pg_tde` 的 `ddl_command_start` 事件触发器（改为 `PROCESS_UTILITY_QUERY` 后正常加密） |
| `R8` | 配置层（TDS + MySQL） | 同实例下 TDS 登录报不支持 `scram-sha-256` HBA 规则 | Babelfish TDS 登录仅接受 `md5` 或 `password` HBA 规则，而 MySQL `caching_sha2_password` 校验 SCRAM 口令（需为 Babelfish 库单独配置 `md5` HBA 规则） |
{.wide}

`R3` 直观说明了为什么静态钩子串链检查不够：四个扩展虽然都正确串链了 `ProcessUtility_hook`、`shmem_request_hook`、`shmem_startup_hook` 与 `object_access_hook`，但 Babelfish 改变了 `object_access_hook` 在 `RemoveRelations()` 中的触发时机假设，导致哪怕根本不加载 Babelfish，OrioleDB 表也无法删除。

### 四种能力在同一实例中同时运行 {#four-coload}

打上上述修正后（2026-11-07，EL9 aarch64，`--enable-debug --enable-cassert`），单个实例同时预加载 `orioledb, pg_tde, babelfishpg_tds, aux_mysql`，并同时监听 5432（PostgreSQL）、1433（TDS）与 3306（MySQL）三个端口：

- **测试套件**：PostgreSQL 官方回归 **233/233**、隔离测试 **123/123** 通过；`pg_tde` 回归 **14/14** 通过；OrioleDB 自带回归 **42/52** 通过（失败项与纯 OrioleDB 内核基线逐行一致）；T-SQL 的 `AFTER` / `INSTEAD OF` 触发器在 `heap`、`tde_heap` 与 `orioledb` 三种表上结果一致；`aux_mysql` 全套测试通过。
- **跨能力互操作**：从 3306 端口通过 MySQL 语法执行 `CREATE TABLE ... ENGINE=OrioleDB` 可建出 OrioleDB 表（大小写不敏感唯一键与 `ON DUPLICATE KEY UPDATE` 生效），执行 `CREATE TABLE ... ENCRYPTION='Y'` 可建出无明文的 `tde_heap` 加密表；单条 SQL 查询可关联 `orioledb`、`tde_heap` 与 `heap` 三种表。
- **透明加密的存储边界（`pg_tde` × OrioleDB）**：开启 `pg_tde.wal_encrypt = on` 后，`pg_wal/` 中 `tde_heap` 与 `orioledb` 表的 WAL 记录均找不到明文，且在 `immediate stop` 崩溃重启后各自 6,000 行数据完整恢复。但由于 OrioleDB 绕过 `smgr`、直接通过 `o_buffers` / `FileWrite` 读写自己的数据文件与 undo，**`orioledb_data/` 下的数据文件依然是明文**。

## 为什么“能跑起来”还不够：ABI 与现成扩展包 {#abi}

在同一个构建环境里从源码编译内核与四个扩展，只证明了源码层面的共存，**不等于对现有 PostgreSQL 扩展生态二进制兼容**。

2026-11-07，我们使用相同 `configure` 参数编译原生 PostgreSQL 18.6 / 18.4，用 libabigail 的 `abidiff` 逐一测量各内核二进制的类型与函数签名变化，并将 PGDG 与 Pigsty 现成的 PostgreSQL 18 扩展 RPM 包原样装入各内核实例做冒烟测试（详见 [ABI 兼容性](/docs/guides/extensions/#abi)与[扩展兼容矩阵](/docs/guides/extensions/)）：

| 内核变体 | `abidiff` 结构体变化 | `abidiff` 签名变化 | `NodeTag` 守卫（`$last_nodetag_no`） | PGDG / Pigsty 现成 PG 18 扩展包 | 针对该内核头文件从源码重编 |
| --- | --- | --- | --- | --- | --- |
| 协议钩子 | 1（`ClientSocket`，内部） | 0 | 不变（`479`） | 所测 11 个 C/Rust 扩展包全部通过 ✅ | 无需重编 |
| Percona 18.4.2（`pg_tde`） | 1（`SMgrRelationData`） | 2（`heap_create`、`mdcreate`） | 不变（`479`） | 全部通过 ✅（TimescaleDB 因 18.4/18.6 小版本符号差异除外） | 原样重编通过 ✅ |
| OrioleDB（`patches18`） | 23 | 11 处改签名，1 处删除 | 不变（`479`） | `pgvector`、VectorChord、`vchord_bm25`、`pg_search`、Citus、TimescaleDB **崩溃** 💥 | `pgvector` 重编通过 ✅；**Citus 14.3、TimescaleDB 2.31、VectorChord 编译失败** ❌ |
| Babelfish 6.2 | 31（含 `FuncExpr`、`SelectStmt`、`ParseState`、`Port`） | 5 | **改变（`479` → `480`）** | Citus **崩溃** 💥；`pg_search` **报错** ❌ | Citus（改名 1 个静态函数）与 VectorChord（pgrx `0.19.3`）重编通过 ✅ |
| 三家合并底座 | 55 | 31 处改签名，1 处删除 | **改变（`479` → `480`）** | 同时继承两边的崩溃与报错 💥 | Citus、TimescaleDB、VectorChord 编译失败 ❌ |
{.wide}

破坏扩展兼容性的根因集中在两处：

1. **Babelfish 改了节点编号并打乱 `Port` 字段偏移**：PostgreSQL 在 `src/backend/nodes/gen_node_support.pl` 中固定了 `$last_nodetag_no = 479`，防止稳定分支改动节点枚举。Babelfish 将它改成了 `480`，导致 `T_OidList` 从 `472` 移到 `473`。任何按编译期枚举值检查节点类型的预编译 C 或 Rust 扩展都会出事：Citus 触发 `list->type == T_List` 断言崩溃，`pg_search` 报 `PgList does not contain oids`。同时 Babelfish 在 `Port` 中间插入 `protocol_config`，导致后面 30 个字段（`remote_host`、`user_name` 等）全部错位，并扩大了 `FuncExpr`（`+3` 字段）与 `SelectStmt`（`+8` 字段）。（此外，预加载 `babelfishpg_tds` 会改变 2 项原生角色回归测试结果，在实例中初始化 Babelfish 后会改变 9 项。）
2. **OrioleDB 修改了访问方法结构体与函数签名**：OrioleDB 虽然保留了 `$last_nodetag_no = 479`，但在 `IndexAmRoutine` 中间插入 5 个回调、在 `TableAmRoutine` 中间插入 6 个回调、在共享内存 `PGPROC` 中间插入 `lastCommittedCSN`。现成的索引扩展按原版大小分配 `IndexAmRoutine`，一加载就触发内核 `amoptions != NULL` 断言崩溃。更严重的是，OrioleDB 删除了 `tuple_insert_speculative`，修改了 `table_tuple_delete`，并将 `index_fetch_tuple` 的行标识从 `ItemPointer` 改成 `Datum tupleid` 加 `is_rowid`——导致 Citus 列存、TimescaleDB 压缩与 VectorChord 连源码重编都无法通过。

## 兼容等级 A 与 B，以及 Mimus 的两阶段路线图 {#roadmap}

为了把“优雅共存”变成可执行的工程约束，ABI 研究定义了两个兼容等级：

- **等级 B（源码兼容）**：扩展不改一行源码、针对底座重编即可通过（不删、不改已有函数和回调签名，新参数走 `*_ext` 函数与旁路路由表）。
- **等级 A（二进制兼容）**：PGDG 与 Pigsty 现成的扩展包原样加载可用（在等级 B 基础上，公共结构体布局一律不动：内核私有结构只在末尾追加字段，`PGPROC` / `ReplicationSlot` 新增字段放进旁路共享内存数组，且保持 `$last_nodetag_no = 479`）。

将 OrioleDB 的 23 处结构体变化与 11 处签名变化按“只加不改”重写，粗估需要 **2–4 人周达到等级 B**、**2–3 人月达到等级 A**（按熟悉 OrioleDB 内部的工程师粗估，非排期承诺，且尚未做原型验证；详见 [OrioleDB](/docs/kernel/orioledb/)）。即便改完，只要 OrioleDB 上游不接纳这层兼容设计，Mimus 每次升级都要重新移植。

各分支跟进上游小版本的速度同样拉开了差距。以 PostgreSQL 18.6（2026-08-11 发布）为例，Percona 在 **+1 天**（`2026-08-12`）跟进，OrioleDB 与 IvorySQL 用了 **+22 天**（`2026-09-02`），Babelfish 用了 **+48 天**（`2026-09-28`）。而在 PostgreSQL `19rc1` 上，目前只有 Mimus 协议钩子和 Percona 补丁完成了适配，Babelfish、OrioleDB 与 IvorySQL 均尚无 PG 19 分支（见 [PostgreSQL 19](/docs/reference/patches/base/)）。

因此，Mimus 按 ABI 边界将内核[路线图](/docs/reference/verification/)切分为两档：

- **Mimus 1（等级 A，保持官方 ABI）**：官方 PostgreSQL 18.x + 12 文件协议钩子 + 改写为“只加不改”的 Percona 存储层补丁。支持 MySQL（`aux_mysql`）、`pg_tde` 透明加密以及 Redis、etcd、S3 网关，原样复用 PGDG 与 Pigsty 现成扩展包，并能与上游 PostgreSQL 同周发布（每个小版本约 1–2 人日）。
- **Mimus 2（加入 SQL Server，独立 ABI）**：合入 Babelfish（用 Babelfish 协议接口 + 2 文件 MySQL 补丁替代 12 文件钩子），接受独立的 ABI 与扩展重编矩阵（待 Babelfish 上游跟进后，每个小版本约 3–5 人日）。
- **OrioleDB 与 IvorySQL**：保持独立内核 flavor，直到上游 PostgreSQL 收录它们所需的存储与目录接口。
