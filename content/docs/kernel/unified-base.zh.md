---
title: "统一底座研究"
description: "2026 年 11 月把 Percona、OrioleDB、Babelfish 与 MySQL 补丁合进一个 PG 18 内核的可行性研究。"
weight: 60
icon: fa-solid fa-layer-group
---

2026-11-07 的可行性研究验证了一个问题：能否用一个 PostgreSQL 18.6（`REL_18_6`，提交 `724edf9b`）内核二进制同时承载透明数据加密（Percona `pg_tde`）、索引组织表存储引擎（OrioleDB）、SQL Server 兼容（Babelfish 6.2）、Oracle 兼容（IvorySQL 5.6）与 MySQL 兼容（OpenHalo 18 / `aux_mysql`）——不加载扩展时保持原生 PostgreSQL 行为，按需或同时加载扩展时启用对应能力。

## 目标与结论 {#goal}

研究围绕五个分支回答了三个问题：

1. **哪些分支适合"共享内核底座 + 扩展"模型？** 五家里有四家——`aux_mysql`、Percona `pg_tde`、OrioleDB 与 Babelfish 6.2——主体逻辑都在可加载扩展中，内核补丁只提供钩子或注册接口。IvorySQL 5.6 则是内核分叉：它修改了 `pg_attribute`、`pg_class`、`pg_proc` 的列，新增了三张系统表（`pg_package`、`pg_package_body`、`pg_force_view`），改动了 `pg_control`，并在 67 个内核文件中散布了 314 处 `compatible_mode` / `DB_ORACLE` 判断（共改动 428 个既有文件）。把 IvorySQL 改造成扩展相当于人年规模的重写，因此 Mimus 用 `orafce` 提供 Oracle 函数，将 IvorySQL 保持为独立 flavor。
2. **"什么都不预加载 = 原生 PostgreSQL"成立吗？** 磁盘格式成立（只要不用 OrioleDB 表）。SQL 行为基本成立：拿上游原版 18.6 的 231 项回归与期望输出去测合并内核，229 项逐字节一致（2 项差异为 Babelfish 语法使 `publication.out` 多了 `at or near`，以及 OrioleDB 新增的 `system background worker` 使 `pg_stat_io` 多出 8 行）。但**二进制兼容（ABI）不成立**：OrioleDB 与 Babelfish 改变了公共结构体布局和解析节点编号，所有第三方扩展必须按底座重编（见 [ABI 兼容性](/docs/kernel/abi/)）。
3. **四家扩展型能力能否同实例共存？** 能。在合并研究树上，`orioledb`、`pg_tde`、`babelfishpg_tds` 与 `aux_mysql` 编译 0 警告，无论是单模式独立运行，还是在同一个实例中四家同时预加载（同时监听 5432、1433、3306 端口），各自测试套件全部通过且无新增失败。

## 源码版本与研究方法 {#method}

下表统计各分支相对于官方 PostgreSQL 18.6（`REL_18_6`，`724edf9b`，2026-08-11）的非测试 `src/` 文件改动：

| 组件 | 源码引用与提交 | 非测试 `src/` 改动 | 新增钩子 | 结构体变化 | 签名变化¹ | 系统表 / 磁盘格式 | 受控新增行² |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 协议钩子 | `pg18-protocol-hooks.patch`（`c4b3cbe`） | 12 文件（2 新），+357/−18 | 0（注册表） | 1（`ClientSocket`，内部） | 0 | 无 | 88% |
| Percona（`pg_tde` 2.2.1） | `release-18.6.1`（`19c3033d`） | 32 代码 + 9 构建（3 新），+689/−268 | 0（注册接口） | 1（`SMgrRelationData`） | 2（`mdcreate`、`heap_create`） | 无（开启时加密 WAL 段） | 76% |
| OrioleDB（`1.10.2` / `b4f9683`） | `patches18`（`cc8c1483`） | 202 代码 + 10 构建（3 新），+5,901/−1,504 | 31 | 23 | 25 | `xl_running_xacts` 加 24 字节；新 TOAST `vartag` | 60% |
| Babelfish 6.2 | `BABEL_6_2_STABLE__PG_18_6`（`6ba0d062`） | 263 代码 + 5 构建（7 新），+14,000/−721 | 143 | 31 | 10 | 无（2 个内核 GUC） | 78% |
| IvorySQL 5.6 | `IvorySQL_5.6`（`74c405c9`） | 526 代码 + 146 构建（98 新），+122,216/−3,438 | 11 | 49 + 系统表行 | 1+ | 改 `pg_attribute`、`pg_class`、`pg_proc`、`pg_control`；3 张新系统表；22 个 GUC | 38% |
{.wide}

¹ 头文件与 `.c` 定义中参数个数变化的函数。² 引用钩子指针或方言开关的新增 C 代码块占比上界。

研究分五步执行：
1. 按子系统与改动性质（结构体、签名、系统表、WAL、GUC、受控比例）做静态画像。
2. 用 `git merge-tree --merge-base=REL_18_6` 做两两与顺序三方合并。
3. 实际合并 Percona 18.6.1 + OrioleDB + Babelfish + 面向 MySQL 的 2 文件（+36/−5）Babelfish 协议小补丁（`exp/unified-mysql`，`src/` 下共改动 447 个文件）。
4. 静态扫描跨分支签名冲突，并核对四个扩展共用的 4 个上游钩子（`ProcessUtility_hook`、`shmem_request_hook`、`shmem_startup_hook`、`object_access_hook`）是否正确串链。
5. 在 EL9 aarch64（GCC 11.5，`--enable-debug --enable-cassert`）上全量编译并跑回归与共存矩阵。

## 文本、编译期与运行期冲突 {#conflicts}

每次只启用一种模式可以减少组合测试，但**省不掉任何内核层冲突**：所有内核补丁始终编译在同一个 `postgres` 二进制中。

### 文本合并冲突 {#text-conflicts}

- **协议钩子对 Percona 与 OrioleDB**：**0 冲突**（共同触及的 `postmaster.c`、`elog.c`、`postinit.c` 自动合并）。
- **协议钩子对 Babelfish**：**6 个文件 11 处冲突**，两边都定义了 `src/include/postmaster/protocol_extension.h` 与 `ProtocolExtensionConfig`。在含 Babelfish 的合并树上，`aux_mysql` 直接走 Babelfish 的 `ProtocolExtensionConfig`，外加 2 文件（+36/−5）小补丁追加 `fn_parse_query` 与 `PROTOCOL_EXTENSION_FALLTHROUGH`。
- **Percona + OrioleDB + Babelfish**：**22 个文件 23 处冲突**：10 处相邻追加、7 处同一调用或条件表达式合并（`heapam.c`、`heapam_handler.c`、`catalog/heap.c`、`tablecmds.c`、`trigger.c`、`spi.c`、`heapam.h`）、2 处常量撞车（`dependency.h` 中 `PERFORM_DELETION_OF_RELATION` 与 `PERFORM_DELETION_SKIP_ENR` 同取 `0x0040`，将 Babelfish 改为 `0x0080`；`lock.h` 同处新增 `255` 与 `3`）、2 处 AIO 回调注册合并（`aio.h`、`aio_callback.c`）、1 处 `TransamVariablesData` 末尾追加字段（`transam.h`）以及 1 处 `README.md`。
- **再叠 IvorySQL**：**45 个代码文件 71 处冲突**，集中在 `nodeModifyTable.c`（11 处）、`functioncmds.c`（6 处）、`namespace.c`（5 处）和 `gen_node_support.pl`（3 处）。

### 隐性编译期与运行期冲突 {#runtime-conflicts}

静态检查、编译与实跑找出了 11 处 `git merge` 不报错的跨分支问题（代码修正共：内核 +30/−10 行、OrioleDB +22/−11 行、Babelfish 扩展 +17/−10 行）：

| 编号 | 阶段 | 现象 | 根因 | 处理 |
| --- | --- | --- | --- | --- |
| **H1** | 静态扫描 | `trigger.c:6836` 编译错误 | OrioleDB 把 `afterTriggerAddEvent()` 从 3 参数改为 5 参数；Babelfish 复合触发器调用点仍传 3 个 | 补传 `NULL, NULL` |
| **C1** | 内核编译 | `trigger.c` 4 个 `-Wint-conversion` 警告（GCC ≥ 14 报错） | OrioleDB 把触发器 `tupleid` 从 `ItemPointer` 改为 `Datum`；Babelfish 的 `ExecIRDeleteTriggersTSQL` / `ExecIRUpdateTriggersTSQL` 仍传 `ItemPointer` | 两函数改用 `Datum`（内核 +6/−6） |
| **C2** | 扩展编译 | Babelfish `forjson.c` 在 `-Werror` 下失败 | OrioleDB 在 `tableam.h` 定义了通用宏 `TABLE_SIZE`，与 `forjson.c` 局部宏同名 | 改 Babelfish 局部宏名（+3/−3） |
| **R1** | 运行期（`pg_tde` + OrioleDB） | 加载 `pg_tde` 时 OrioleDB 建表报错 | `pg_tde` 禁用旧 `RelationCreateStorage()`；OrioleDB 有 3 处调用旧接口 | 改调 `RelationCreateStoragePercona()`（OrioleDB +12） |
| **R2** | 运行期（OrioleDB + Babelfish） | 默认 AM 为 `orioledb` 时 T-SQL 建表报 `unrecognized SI message ID: -7` | Babelfish `SIMessageIsForTempTable()` 遇到未知失效消息 ID 报错；OrioleDB 新增 `-7`（PG 18 新增 `-6`） | 对 `-6`、`-7` 返回 `false`（内核 +11） |
| **R3** | 运行期（**仅开 OrioleDB**） | 合并内核上**所有 OrioleDB 表都删不掉**（`missing entries in o_indices`），不加载 Babelfish 也复现 | Babelfish 在 `RemoveRelations()` 中只要见 `object_access_hook` 非空就提前调一次 `InvokeObjectDropHook`；OrioleDB 把它当成正式删除，提前删了索引登记 | 新增专用 `pre_drop_relation_hook` 供 Babelfish 使用（内核 +13/−4，Babelfish +14/−7） |
| **R4** | 运行期（OrioleDB + Babelfish） | T-SQL 出错清理触发 `Assert("DoLocalLockExist(&locktag)")` | Babelfish 对内存临时表（`ENR`）不加锁；OrioleDB 删除钩子断言所有被删关系都持锁 | 锁断言只对 OrioleDB 表生效（OrioleDB +10/−11） |
| **R5** | 运行期（Babelfish + 非 heap 默认 AM） | 默认 AM 设为 `tde_heap` 或 `orioledb` 时，T-SQL `@t` 表变量与 `#temp` 表报 `OID 2601 in ENR` | Babelfish 内存目录（`ENR`）只支持 `heap` 表 | **未修。** Babelfish 库 `default_table_access_method` 保持 `heap` |
| **R6** | 配置 | 在 Babelfish 库 `CREATE EXTENSION pg_tde` 落入 `information_schema_tsql` | Babelfish 库 `search_path` 首位为该 schema | 显式加 `SCHEMA public` |
| **R7** | 运行期（`aux_mysql` + `pg_tde`） | MySQL `ALTER TABLE … ENCRYPTION='Y'` 建出的 `tde_heap` 表在磁盘上是明文 | `aux_mysql` 用 `PROCESS_UTILITY_SUBCOMMAND` 执行内部 DDL，跳过了 `pg_tde` 的 `ddl_command_start` 事件触发器 | 改为 `PROCESS_UTILITY_QUERY`，实测无明文 |
| **R8** | 配置（TDS + MySQL） | TDS 登录在 `scram-sha-256` HBA 规则下失败 | Babelfish TDS 登录只接受 `md5` 或 `password` HBA 规则 | 给 Babelfish 库单配一条 `md5` 规则 |
{.wide}

## 组合矩阵与边界 {#matrix}

2026-11-07 在合并研究内核（EL9 aarch64，`--enable-debug --enable-cassert`）上的实测结果：

| 组合 | 同一实例 | 同一数据库 | 同一张表 | 实测结果与边界 |
| --- | --- | --- | --- | --- |
| 原生 PG（不预加载） | ✅ | ✅ | ✅ | 合并树回归 233/233、隔离 123/123；对照上游原版 18.6 期望输出 229/231 一致 |
| `aux_mysql` × `pg_tde` | ✅ | ✅ | ✅ | `CREATE TABLE` 与 `ALTER TABLE … ENCRYPTION='Y'`（含 R7 修正）生成的 `tde_heap` 文件均无明文 |
| `aux_mysql` × OrioleDB | ✅ | ✅ | ✅ | `ENGINE=OrioleDB` 建出 OrioleDB 表；`_ci` 唯一键、`ON DUPLICATE KEY UPDATE`、自增与事务正常。不支持 XA 与 `ALTER TABLE … SET ACCESS METHOD` |
| `aux_mysql` × Babelfish | ✅ | 不建议 | — | 5432、3306、1433 三端口并存且各自测试全过。建议分库以隔离库级 `CREATE CAST`（47 对 229 个）及 Babelfish 的 `md5` HBA 规则（R8） |
| `pg_tde` × OrioleDB | ✅（R1） | ✅ | ❌ | 一张表只能选一种访问方法。跨引擎关联查询正常；`pg_tde.wal_encrypt = on` 加密 OrioleDB 的 WAL 且崩溃恢复完整，**但 `orioledb_data/` 表与 undo 文件仍是明文** |
| `pg_tde` × Babelfish | ✅ | ✅ | ✅ | 显式 `tde_heap` 表支持 `CREATE TABLE`、`SELECT INTO`、`TRUNCATE` 与触发器且文件已加密；默认 AM 必须保持 `heap`（R5） |
| OrioleDB × Babelfish | ✅（R2–R4） | ✅ | ✅（显式） | 建在 `orioledb` 上的 T-SQL 表建删与触发器正常；默认 AM 必须保持 `heap`（R5） |
| 四家同时预加载 | ✅ | MySQL / TDS 分库 | 按上列规则 | PG 回归、OrioleDB（42/52，基线 41/52）、`pg_tde`（14/14）、T-SQL 套件与 `aux_mysql` 全套全部通过，无新增失败 |
{.wide}

> [!IMPORTANT] Babelfish 对原生 PostgreSQL 角色管理的影响
> 预加载 `babelfishpg_tds` 会使 2 项官方回归出现差异（`privileges`、`create_role`）；在任一数据库中初始化 Babelfish 后会使 9 项回归出现差异，因为 Babelfish 保护其创建的登录角色，波及其他库中的原生角色管理。开启 Babelfish 的实例不宜兼做无关的普通 PostgreSQL 角色管理。

## 两档底座对比与工作量粗估 {#conclusion}

以下工作量数字来自 2026-11-07 研究对一名熟悉 PostgreSQL 内核工程师的**粗估，非排期承诺**：

| 维度 | **底座-L（ABI 兼容 → Mimus 1）** | **底座-F（四家补丁合并；Mimus 2 为去掉 OrioleDB 的子集）** |
| --- | --- | --- |
| 内核补丁 | 官方 PG 18.x + 12 文件协议钩子 + Percona 存储层补丁（只加不改包装） | 底座-L + Babelfish 补丁（取代 12 文件钩子）+ OrioleDB 补丁 + 3 个修正（+30/−10） |
| 支持能力 | 原生 PG、MySQL（`aux_mysql`）、`pg_tde`，外加服务型网关（Redis、etcd、S3） | 底座-L + SQL Server（Babelfish TDS/T-SQL）+ OrioleDB |
| 官方 PG 18 扩展 ABI | **兼容（等级 A）**：直接复用 PGDG 与 Pigsty 现成包 | **不兼容**：所有扩展需重编；OrioleDB 还会导致 Citus、TimescaleDB、VectorChord 编译失败 |
| 首次集成（粗估） | 约 1–1.5 人月 | 含 OrioleDB 约 3–4 人月到 beta；Mimus 2（加 Babelfish、不含 OrioleDB）粗估约 2–2.5 人月到 beta |
| 小版本跟进（粗估） | 每次约 1–2 人日，可与官方同周发布 | 每次约 3–5 人日，受最慢分支制约（18.6 上：Percona +1 天、OrioleDB +22 天、IvorySQL +22 天、Babelfish +48 天） |
{.wide}

Mimus 采用**底座-L 作为 Mimus 1**，把改变 ABI 的 Babelfish 放进 **Mimus 2**，并将 **OrioleDB** 与 **IvorySQL** 保持为独立 flavor。见[路线图](/docs/intro/roadmap/)。

## 研究局限 {#limits}

- **平台与构建模式**：全部编译与测试均于 2026-11-07 在 EL9 aarch64（GCC 11.5，`--enable-debug --enable-cassert`）下完成，未测发布构建与性能。PostgreSQL 的 `configure` 默认不开 `--enable-depend`，修改 `ProtocolExtensionConfig` 后若不清理重编，会因旧目标文件导致连接即崩溃。
- **未跑的测试套件**：Babelfish 的 1,973 项 JDBC 套件及 .NET / Python TDS 驱动未跑（T-SQL 用最小 Python TDS 7.4 客户端测试）；`pg_tde` 依赖 OpenBao / KMIP 的 TAP 用例与 WAL 加密下的 OrioleDB 逻辑解码未在合并树上测试。
- **跨协议扩展能力**：从 MySQL 或 TDS 客户端跨协议访问 PostGIS、`pgvector`、VectorChord、Citus 或 TimescaleDB 尚未测试。
