---
title: "扩展兼容矩阵"
description: "现成与重编的扩展包在各内核变体上的测试结果及原因。"
weight: 40
icon: fa-solid fa-puzzle-piece
---

2026-11-07（EL9 aarch64，`--enable-debug --enable-cassert`），测试将 PGDG 与 Pigsty 现成的 PostgreSQL 18 RPM 二进制包（按官方 PostgreSQL 18.6 头文件编译）原样安装到各内核变体的全新实例中做冒烟检查。对报错或崩溃的扩展，再针对目标内核的头文件从源码重编，以区分"重编即可解决的布局错位"与"必须修改源码的接口签名变化"。

## 现成扩展包矩阵 {#stock-matrix}

图例：`✅` 原样加载并通过冒烟测试 · `❌` 运行时报错 · `💥` 后端崩溃（断言失败或段错误）。测试日期：2026-11-07。

| 扩展 | 类型 | 原生 18.6 | 18.6 + 协议钩子 | Babelfish 6.2 | OrioleDB | 统一底座 |
| --- | --- | --- | --- | --- | --- | --- |
| PostGIS 3.6 | C，空间类型与索引 | ✅ | ✅ | ✅ | ✅ | ✅ |
| `pgvector` 0.8 | C，索引访问方法 | ✅ | ✅ | ✅ | 💥 ³ | 💥 ³ |
| Citus 14.3 | C，分布式表与列存 TableAM | ✅ | ✅ | 💥 ¹ | 💥 ⁴ | 💥 ⁴ |
| TimescaleDB 2.31 | C，超表与压缩 | ✅ | ✅ | ✅ | 💥 ⁴ | 💥 ⁴ |
| `pg_cron` | C，后台定时任务 | ✅ | ✅ | ✅ | ✅ | ✅ |
| `orafce` | C，Oracle 兼容函数 | ✅ | ✅ | ✅ | ✅ | ✅ |
| VectorChord（`vchord`） | Rust（pgrx），索引访问方法 | ✅ | ✅ | ✅ ⁵ | 💥 ³ | 💥 ⁴ ⁵ |
| `vchord_bm25` + `pg_tokenizer` | Rust（pgrx），BM25 索引访问方法 | ✅ | ✅ | ✅ | 💥 ³ | 💥 ³ |
| `pg_search`（ParadeDB） | Rust（pgrx），索引访问方法 + 自定义扫描 | ✅ | ✅ | ❌ ¹ | 💥 ³ | 💥 ³ |
| `pg_graphql` | Rust（pgrx），GraphQL 查询 | ✅ | ✅ | ✅ | ✅ | ✅ |
| `pgs3` | Rust（pgrx），后台进程 + S3 HTTP | ✅ ² | ✅ ² | ✅ ² | ✅ ² | ✅ ² |
{.matrix .wide}

1. **Babelfish 解析树节点与节点编号偏移**：Babelfish 在解析树节点结构体中添加字段，并插入了新的 `NodeTag`，使 `T_OidList` 的编号从 `472` 变成 `473`（`$last_nodetag_no` 从 `479` 变成 `480`）。现成 Citus 二进制触发 `list->type == T_List` 断言或因节点结构体布局错位而段错误；现成 `pg_search` 报 `PgList does not contain oids`。只要现成二进制检查节点编号，无论 C 还是 Rust 编写，在 Babelfish 内核上都不安全；其余扩展冒烟通过只是未触及偏移的节点。
2. **`pgs3` 冒烟方式**：在全部内核变体上，`pgs3` 后台进程均能正常启动，HTTP 端点对未签名请求返回 `403 Forbidden`，表明 S3 协议层工作正常。
3. **OrioleDB `IndexAmRoutine` 布局变化**：OrioleDB 在 `IndexAmRoutine` 中间插入了 5 个回调字段。按官方头文件编译的扩展分配的结构体偏小且字段按旧偏移写入，触发内核 `amoptions != NULL` 断言崩溃。
4. **OrioleDB `TableAmRoutine` 与索引取元组签名变化**：OrioleDB 删除了 `tuple_insert_speculative`，修改了 `TableAmRoutine` 中 `table_tuple_delete` 等回调的参数，并把 `index_fetch_tuple` 的参数从 `ItemPointer` 改为 `Datum tupleid` 加 `is_rowid`。现成二进制运行时直接崩溃，从源码重编也会因签名不匹配而编译失败。
5. **VectorChord 重编结果**（使用 pgrx `0.19.3`、GCC ≥ 14 与 `libclang`）：针对 Babelfish 6.2 内核重编通过且测试通过，pgrx 能从修改后的头文件重新生成正确绑定；针对统一底座重编时，pgrx 绑定生成正常，但 VectorChord 调用 `index_fetch_tuple` 的位置仍传 `ItemPointer`，编译失败，必须改扩展源码。

## 源码重编结果 {#rebuild}

针对现成包失败的扩展，按目标内核头文件从源码重编的结果如下：

| 扩展 | Babelfish 6.2 | OrioleDB | 统一底座 |
| --- | --- | --- | --- |
| `pgvector` 0.8 | 现成包已通过 | 直接重编通过 ✅ | 直接重编通过 ✅ |
| Citus 14.3 | Babelfish 导出的 `check_log_statement` 与 Citus 的同名 `static` 函数冲突，改名 1 处后编译并测试通过 ✅ | **编译失败**：Citus 列存使用被 OrioleDB 改动签名的 `TableAmRoutine` 接口（`tuple_insert_speculative`、`table_tuple_delete`） | **编译失败**（原因同左） |
| TimescaleDB 2.31 | 现成包已通过 | **编译失败**：压缩模块使用被 OrioleDB 改动签名的 `TableAmRoutine` 接口 | **编译失败**（原因同左） |
| VectorChord（`vchord`） | 用 pgrx `0.19.3` 直接重编并测试通过 ✅ | 未单独重编（与统一底座同受 `index_fetch_tuple` 签名变化影响） | **编译失败**：OrioleDB 改动了 `index_fetch_tuple` 签名 |
| `pg_search`（ParadeDB） | **未验证**（下载第三方源码受沙箱权限策略拦截；预计重编更新 `NodeTag` 绑定后可解决节点编号问题） | 未重编 | 未重编 |
{.wide}

## Percona 18.4.2 与 pg_tde {#percona}

5 个 C 扩展（PostGIS 3.6、`pgvector` 0.8、Citus 14.3、TimescaleDB 2.31、`pg_cron`）同时在打了协议钩子的 Percona Server for PostgreSQL 18.4.2 内核上做了测试（共修改 10 个头文件：Percona 9 个加协议钩子的 `libpq-be.h`）：

- **PostGIS 3.6、`pgvector` 0.8、Citus 14.3、`pg_cron`**：现成 PG 18.6 包原样加载通过（`✅`）。
- **TimescaleDB 2.31**：按 PostgreSQL 18.6 编译的现成包在 Percona 18.4.2 上报 `undefined symbol: visibilitymap_clear_locked`。该符号在 PostgreSQL 18.6 才引入，属于 18.4 与 18.6 的小版本差异，而非 Percona 补丁破坏 ABI；针对 18.4.2 源码树重编后测试通过（`✅`）。在基于 18.6 的 Percona 补丁树上（以及完成 [pg_tde 存储层补丁](/docs/kernel/storage-patches/#add-only)所述的只加不改包装后），现成 18.6 扩展包可直接加载。

> [!WARNING] 加载 `pg_tde` 时的运行时守卫
> 当实例预加载 `pg_tde` 后，Percona 内核会把全局变量 `percona_allow_upstream_smgr_api` 置为 `false`，禁止调用上游旧接口 `RelationCreateStorage()`、`smgrcreate()` 和 `index_create()`，以防其他扩展绕过 `pg_tde` 建出明文文件。Percona 提交说明已写明且统一底座实测确认：在加载了 `pg_tde` 的实例中，TimescaleDB、Citus 列存与未打补丁的 OrioleDB 在创建存储时会报错。

## 测试局限 {#limits}

- 所有测试均于 2026-11-07 在 EL9 aarch64（`--enable-debug --enable-cassert`）下通过原生 PostgreSQL 会话单独执行。
- 现成二进制在 Babelfish 或 OrioleDB 内核上通过冒烟，仅代表所测路径未触及错位的结构体字段或偏移的 `NodeTag` 编号，不能证明该二进制在 Babelfish 或 OrioleDB 内核上具备完整 ABI 兼容。
- 跨协议使用扩展能力——即从 MySQL 或 TDS 客户端通过 MySQL 或 T-SQL 语法读写 PostGIS 几何列、`pgvector` / VectorChord 向量索引、Citus 分布式表或 TimescaleDB 超表——**尚未测试**。
