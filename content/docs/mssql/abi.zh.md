---
title: "ABI 影响"
description: "为什么携带 Babelfish 内核补丁会让 Mimus 拥有独立的 ABI 和扩展构建矩阵，以及为什么将它放进 Mimus 2。"
weight: 30
icon: fa-solid fa-scale-balanced
---

Babelfish 虽然把 TDS 线协议处理和 T-SQL 解析器放在可加载扩展中，但这些扩展依赖对 PostgreSQL 内核的深度修改。只要 `postgres` 二进制合入了 Babelfish 的内核补丁——无论运行实例是否预加载 `babelfishpg_tds`——它的二进制接口（ABI）就不再与官方 PostgreSQL 兼容。

跨所有分支的完整内核比对见 [ABI 兼容性](/docs/kernel/abi/)。

## Babelfish 在内核中改动了什么 {#changes}

相对于官方 PostgreSQL 18.6（`REL_18_6`，提交 `724edf9b`），Babelfish 6.2（`BABEL_6_2_STABLE__PG_18_6`，提交 `6ba0d062`）修改了 `src/` 下 263 个代码文件与 5 个构建文件（+14,000/−721 行），触及 **93 个头文件**并新增 143 个钩子。

2026-11-07（EL9 aarch64，`--enable-debug --enable-cassert`），使用 libabigail 的 `abidiff` 对比相同 `configure` 参数编译的 Babelfish 6.2 与官方 PostgreSQL 18.6 的 `postgres` 二进制（见 [abidiff 实测结果](/docs/kernel/abi/#abidiff)），发现三类二进制不兼容：

| 类别 | Babelfish 6.2 实测结果 | 具体改动与机制 |
| --- | --- | --- |
| 公共结构体与枚举布局 | **31 个结构体变化** | 向 `FuncExpr`（+3）、`SelectStmt`（+8）、`CoalesceExpr`、`CreateStmt`、`InsertStmt`、`UpdateStmt`、`DeleteStmt`、`ViewStmt`、`ResTarget`、`ParseState`、`CachedPlanSource`、`TriggerDesc` 及 GUC 结构追加字段；在 `Port` 结构中间插入 `protocol_config`，使后续 `remote_host`、`user_name` 等 30 个字段全部错位 |
| 解析树 `NodeTag` 守卫 | **改变（`479` → `480`）** | 在枚举末尾前插入新节点类型并修改 `src/backend/nodes/gen_node_support.pl` 的 `$last_nodetag_no`，导致 `T_OidList` 编号从 `472` 顺延为 `473`（见 [NodeTag 守卫](/docs/kernel/abi/#nodetag)） |
| 导出函数签名 | **5 处叶子变化**（`abidiff`）；静态扫描头文件与定义共 10 处参数个数变化 | 为 `HeapTupleSatisfiesVisibility`、`HeapTupleSatisfiesUpdate`、`HeapTupleSatisfiesVacuum`、`HeapTupleSatisfiesVacuumHorizon` 增加 `Relation` 参数 |
{.wide}

为什么这些改动会破坏现成的预编译扩展：

- **节点分配偏小与字段偏移错位**：按官方 PostgreSQL 18 头文件编译的扩展在调用 `makeNode(FuncExpr)` 或通过 `MyProcPort->user_name` 读取连接信息时，使用的是官方结构体大小与字段偏移，在 Babelfish 后端中会越界或读错内存（见[需求本身与实现方式的区别](/docs/kernel/abi/#need-vs-choice)）。
- **`NodeTag` 枚举值顺延**：任何检查 `IsA(node, OidList)` 或按官方枚举值判断节点类型的预编译 C 或 Rust（`pgrx`）扩展，在运行时仍拿 `472` 去比对，而 Babelfish 内核生成的 `T_OidList` 已经是 `473`。

## 对现成扩展与源码重编的影响 {#extensions}

2026-11-07，将 11 个 PGDG 与 Pigsty 现成的 PostgreSQL 18 扩展包原样装入 Babelfish 6.2 实例做冒烟测试，并对失败扩展针对 Babelfish 头文件从源码重编（完整表见[扩展兼容矩阵](/docs/kernel/extensions/#stock-matrix)与[源码重编结果](/docs/kernel/extensions/#rebuild)）：

| 扩展 | 现成 PG 18 包在 Babelfish 6.2 上的表现 | 针对 Babelfish 6.2 头文件从源码重编 |
| --- | --- | --- |
| Citus 14.3（C） | **后端崩溃**（`list->type == T_List` 断言失败 / 解析节点布局错位） | 重命名 1 个与 Babelfish 导出符号撞名的 `static` 函数（`check_log_statement`）后**编译并测试通过** |
| `pg_search`（ParadeDB，Rust/pgrx） | **运行时报错**（`T_OidList` 从 `472` 变为 `473`，报 `PgList does not contain oids`） | **未验证**（下载源码受沙箱权限策略拦截；预计 pgrx 按 Babelfish 头文件重新生成 `NodeTag` 绑定后即可解决） |
| VectorChord（`vchord`，Rust/pgrx） | 冒烟通过 | 用 pgrx `0.19.3` **直接重编并测试通过** |
| PostGIS 3.6、`pgvector` 0.8、TimescaleDB 2.31、`pg_cron`、`orafce`、`vchord_bm25`、`pg_graphql`、`pgs3` | 冒烟通过 | 未单独重编（未撞上签名冲突） |
{.wide}

从实测结果可以得出两条结论：

1. **现成包通过冒烟不代表二进制安全。** PostGIS 或 `pgvector` 通过冒烟，只是因为所测语句恰好没有读取 `Port`、`ParseState`、`SelectStmt` 中错位的字段或顺延的 `NodeTag` 编号。凡是在含 Babelfish 补丁的内核上分发的扩展，都必须针对该内核头文件全部重编。
2. **Babelfish 基本保持了源码兼容（等级 B）。** 与改动 `TableAmRoutine` 和 `index_fetch_tuple` 签名导致 Citus、TimescaleDB、VectorChord 编译失败的 OrioleDB 不同，绝大部分不直接调用底层 heap 可见性函数的扩展针对 Babelfish 头文件重编时无需修改源码或只需极小改动（见 [A / B 两级兼容](/docs/kernel/abi/#levels)）。

## 对版本发布节奏的影响 {#cadence}

把 Babelfish 放进内核还会使 Mimus 的发版节奏受制于 Babelfish 上游的移植进度：

- **小版本跟进**：PostgreSQL 18.6 于 2026-08-11 发布后，Percona 在 **+1 天**（`2026-08-12`）跟进，OrioleDB 在 **+22 天**（`2026-09-02`）跟进，而 Babelfish 的 18.6 移植提交在 **+48 天**（`2026-09-28`）后才合入。
- **大版本跟进**：截至 2026 年 11 月（PostgreSQL 19 已发 RC1），Babelfish 尚无 PostgreSQL 19 分支（见 [PostgreSQL 19 演进](/docs/kernel/pg19/)）。

## 两步走决策：Mimus 1 与 Mimus 2 {#decision}

基于 ABI 断裂与发版节奏两项约束，Mimus 将路线图拆成两步（见[路线图](/docs/intro/roadmap/#babelfish-decision)）：

1. **Mimus 1（等级 A 二进制兼容）**：内核只携带 12 文件协议钩子与 Percona 存储层补丁（经只加不改包装）。保持 `$last_nodetag_no = 479` 与公共结构体零变化，直接复用 PGDG 与 Pigsty 现成的 PostgreSQL 18 扩展包，先交付 PostgreSQL、MySQL、Redis、etcd 与 S3，并与官方 PostgreSQL 小版本同周发布。
2. **Mimus 2（加入 SQL Server / Babelfish）**：在同一源码树中合入 Babelfish 内核补丁与 `ProtocolExtensionConfig` 协议框架。Mimus 2 接受独立的 ABI，针对所支持的 Linux 发行版与架构建立自己的扩展重编矩阵，并按 Babelfish 的大/小版本节奏演进。
