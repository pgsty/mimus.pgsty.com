---
title: "ABI 兼容性"
description: "哪些补丁破坏了与官方 PostgreSQL 的二进制兼容（abidiff 实测），以及只加不改的规则。"
weight: 30
icon: fa-solid fa-scale-balanced
---

PostgreSQL 扩展针对特定服务端构建的头文件编译。如果内核补丁改变了结构体大小、字段偏移、导出函数签名或解析树节点编号，PGDG 与 Pigsty 现成的扩展二进制包在加载时就可能崩溃或读错内存。

## abidiff 实测结果 {#abidiff}

2026-11-07（EL9 aarch64，`--enable-debug --enable-cassert`），用相同的 `configure` 参数编译官方 PostgreSQL 18.6 / 18.4 与各分支，再用 libabigail 的 `abidiff` 逐个比对 `postgres` 二进制中类型与函数签名的叶子变化。

| 内核变体 | 结构体布局变化 | 函数签名变化 | `NodeTag` 守卫 | 现成 PG 18 扩展包实测 |
| --- | --- | --- | --- | --- |
| 协议钩子 | 1：`ClientSocket` 末尾加 `protocol_id`（postmaster 内部结构） | 0 | 不变（`479`） | 所测现成包全部通过 |
| Percona 18.4.2（`pg_tde` 补丁） | 1：`SMgrRelationData`（删了 `md` 私有字段） | 2：`heap_create`、`mdcreate` 加参数 | 不变（`479`） | 全部通过（TimescaleDB 缺符号是 18.4 与 18.6 的小版本差异） |
| OrioleDB（18.6 上的 `patches18`） | 23 | 11 处改签名，1 个函数删除 | 不变（`479`） | `pgvector`、VectorChord、`pg_search`、Citus、TimescaleDB 崩溃 |
| Babelfish 6.2（基于 18.6） | 31，含 `FuncExpr`、`SelectStmt`、`ParseState`、`Port`、GUC 结构 | 5 | 改变（`479` → `480`） | Citus 崩溃，`pg_search` 报错 |
| 合并研究底座（Percona 18.6.1 + OrioleDB + Babelfish） | 55 | 31 处改签名，1 个删除 | 改变（`479` → `480`） | 多项崩溃或重编失败，见[扩展兼容矩阵](/docs/kernel/extensions/) |
{.wide}

## NodeTag 守卫 {#nodetag}

PostgreSQL 在 `src/backend/nodes/gen_node_support.pl` 中固定了最后一个解析树节点类型的编号，用来防止稳定分支破坏 ABI：

```perl
my $last_nodetag_no = 479;
```

只要补丁在枚举末尾之前插入新节点类型，后续所有节点编号都会顺延，不修改 `$last_nodetag_no` 就无法通过编译。

- 协议钩子、Percona 与 OrioleDB 都保留了 `$last_nodetag_no = 479`。
- Babelfish 把 `$last_nodetag_no` 改成了 `480`。新增节点使 `T_OidList` 的编号从 `472` 变成 `473`。任何按官方枚举值检查节点类型的现成二进制（无论 C 还是 Rust 编写）在运行时都会出错：Citus 触发 `list->type == T_List` 断言失败，`pg_search` 报 `PgList does not contain oids`。

## 需求本身与实现方式的区别 {#need-vs-choice}

一项能力是否必然破坏 ABI，取决于它向内核索取什么。下表补丁规模按同版本官方源码的非测试 `src/` 文件统计。

| 能力 | 补丁规模（`src/`） | 结构体变化 | 函数签名变化 | 本质上需要内核提供什么 | 能否做到零破坏 |
| --- | --- | --- | --- | --- | --- |
| MySQL（协议钩子） | 12 个文件，+357/−18 | 1 | 0 | 连接级接管点：多监听一个端口，把握手、命令循环、解析入口、结果输出交给扩展 | 能，现在对扩展已是零影响 |
| TDE（Percona 补丁） | 33 个文件，约 +650/−250 | 1 | 2 | 拦截数据文件与 WAL 的全部读写；重写表时把旧 `RelFileLocator` 传给存储层 | 能，保留旧函数包装与原结构体布局粗估约 1–2 人日 |
| OrioleDB | 214 个文件，+5.6k/−1.5k | 23 | 11 + 1 删除 | 换掉存储引擎基本模型：行标识不再固定为 TID，引入 CSN/undo MVCC 与索引组织表 | 能，但要新增一整套并行 `_ext` 接口（见 [OrioleDB](/docs/kernel/orioledb/)） |
| Babelfish | 258 个文件，+12.9k/−0.7k | 31 | 5 | 在解析、分析、执行各处改变 SQL 语义（改动 `FuncExpr`、`SelectStmt`、`Port`） | 很难，除非重新设计 T-SQL 状态挂接方式 |
{.wide}

同一种能力因实现方式不同，ABI 后果也截然不同：

- Mimus 的协议钩子只在 `ClientSocket`（`libpq-be.h`）末尾追加 `int protocol_id`，该结构只在 `postmaster.c`、`launch_backend.c` 和 `backend_startup.c` 之间传递。在不启用 Windows `EXEC_BACKEND` 的前提下，若要做到字面意义的零结构体改动，postmaster 只需在 `fork()` 前把协议号写入全局变量。
- Babelfish 的协议框架把 `protocol_config` 插在 `Port` 结构体中间，导致后面的 `remote_host`、`user_name` 等 30 个字段全部错位，扩展通过 `MyProcPort` 读取这些字段时就会读错内存。
- Mimus 后续加深 MySQL 语义时，同样遵守"只加全局钩子指针、用 `ExtensibleNode` 或按节点指针建旁路表，绝不往已有解析树节点加字段"的规则。

## A / B 两级兼容 {#levels}

2026 年 11 月的 ABI 研究定义了两级兼容目标：

| 等级 | 含义 | 内核补丁规则 | OrioleDB 改写工作量粗估（估算，非承诺） |
| --- | --- | --- | --- |
| **等级 B：源码兼容** | 扩展不改一行源码，针对底座重编即可 | 不删、不改已有函数和回调的签名；新参数走新增的 `*_ext` 函数，执行器按表的访问方法分派 | 粗估 2–4 人周（前提是熟悉 OrioleDB 内部实现） |
| **等级 A：二进制兼容** | PGDG / Pigsty 现成的扩展包直接安装可用 | 在等级 B 基础上，所有公共结构体布局不动：内核私有结构只在末尾加字段；共享内存数组（`PGPROC`、`ReplicationSlot`）用旁路数组；扩展分配的结构（`IndexAmRoutine`、`TableAmRoutine`）用旁路登记表 | 粗估 2–3 人月；若 OrioleDB 上游不接纳这层兼容设计，每次上游发版还需承担重新移植成本 |
{.wide}

Mimus 1 要求达到**等级 A**：只包含协议钩子（已满足等级 A）和 Percona 存储层补丁（恢复 `heap_create`、`mdcreate` 旧签名并保持 `SMgrRelationData` 布局后即满足等级 A，见 [pg_tde 存储层补丁](/docs/kernel/storage-patches/#add-only)）。Babelfish 放进 Mimus 2，接受独立 ABI 与扩展重编矩阵；OrioleDB 保持独立 flavor。

## 用工具守住只加不改 {#enforcement}

Mimus 1 在小版本演进中通过三项检查守住等级 A：

1. 每次内核变更在 CI 中对同版本官方 PostgreSQL 运行 `abidiff`：公共结构体与导出函数要求零叶子变化，例外必须进入白名单并写明理由。
2. 保持 `src/backend/nodes/gen_node_support.pl` 中的 `$last_nodetag_no = 479` 不动。
3. 每次发布前跑一遍[扩展兼容矩阵](/docs/kernel/extensions/)中的现成包冒烟检查。

> [!NOTE] 分析边界
> - **二进制共存不等于功能互通。** 即使在满足等级 A 或等级 B 的底座上，面向 heap 表编写的扩展也不会自动支持建在 OrioleDB 表上；从 MySQL 或 TDS 客户端跨协议调用 PostgreSQL 扩展能力也尚未测试。
> - **设计判断尚未做原型验证。** 上述针对 Percona 与 OrioleDB 补丁的只加不改改写方案，是根据 2026-11-07 的 `abidiff` 结果与源码阅读做出的设计判断，尚未在代码上实际改写验证。
