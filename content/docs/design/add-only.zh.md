---
title: D4 内核补丁只加不改
description: 底座补丁只能新增钩子、新函数和内核私有结构末尾的字段，不改公共结构布局、函数签名和节点编号；用 abidiff 和 PG 自带的节点编号守卫检查。
weight: 40
icon: fa-solid fa-scale-balanced
---

| 状态 | 日期 | 适用 |
| --- | --- | --- |
| 已采纳（CI 未接入） | 2026-11-07 | 底座的所有内核补丁 |

## 背景 {#context}

PGDG 和 Pigsty 为每个 PostgreSQL 大版本提供数百个现成的扩展包，它们按官方头文件编译。内核补丁一旦改变公共结构体的布局或函数签名，这些包装进去就可能读错字段、调错函数，表现为断言失败、段错误，或者更糟的静默错误。底座能不能直接复用整个扩展生态，取决于补丁守不守 ABI。

## 决定 {#decision}

进入底座的补丁只允许：

- 新增钩子（全局函数指针）、新函数、新头文件、注册接口；
- 在内核自己分配、扩展只读的私有结构末尾加字段；
- 在枚举末尾追加值。

不允许：

- 在公共结构体中间插字段、删字段、改字段类型；
- 改已有函数或回调的签名；需要新参数时保留旧函数，另加一个新版本；
- 改变解析节点编号。

用两样工具守住：

1. 每次底座变更，用 libabigail 的 `abidiff` 把 `postgres` 二进制与相同 configure 参数编译的原生 PostgreSQL 比较。公共结构体和函数要求零变化，例外必须进白名单并说明理由。
2. 保持 PostgreSQL 自带的节点编号守卫不动：`gen_node_support.pl` 固定了最后一个节点类型的编号（PG 18 为 479），编号一变构建就失败。

## 依据 {#evidence}

abidiff 实测（2026-11-07，EL9 aarch64，debug + cassert，与同版本原生 PG 比较）：

| 补丁 | 规模（不含测试） | 结构体布局变化 | 函数签名变化 | 节点编号 |
| --- | --- | --- | --- | --- |
| 协议钩子 | 12 个文件，+357/−18 | 1：`ClientSocket` 末尾加字段，postmaster 内部结构 | 0 | 不变 |
| Percona（供 `pg_tde`） | 33 个文件，约 +650/−250 | 1：`SMgrRelationData`，存储层内部 | 2：`heap_create`、`mdcreate` | 不变 |
| OrioleDB | 214 个文件，+5,568/−1,520 | 23 | 11 处改签名，1 个函数删除 | 不变（守卫保持 479） |
| Babelfish 6.2 | 258 个文件，+12,920/−698 | 31，包括 `FuncExpr`、`ParseState`、`Port`、GUC 结构 | 5 | 改变（守卫改为 480） |
| 合并底座（三家 + 钩子） | — | 55 | 31 处改签名，1 个函数删除 | 改变 |
{.wide}

"能不能改成零破坏"取决于需求本身，而不是规模：

- MySQL 与 TDE 本质上只需要钩子和注册接口，现有的那点变化属于实现选择，可以改掉。
- OrioleDB 要换掉行标识和 MVCC 模型，需求本身就深，但仍可用新增的并行接口表达，见 [D7](/docs/design/orioledb/)。
- Babelfish 的改动遍布语义层，很难不碰公共结构，见 [D6](/docs/design/babelfish-ivorysql/)。

## 结构体变化的三类处理 {#classes}

| 类别 | 例子 | 为什么破坏 ABI | 改法 |
| --- | --- | --- | --- |
| 内核分配、扩展只读 | `IndexScanDescData`、`TransamVariablesData` | 字段插在中间，扩展按旧偏移读后面的字段就会读错 | 新字段挪到末尾 |
| 共享内存数组 | `PGPROC`、`ReplicationSlot` | 扩展按编译时的 `sizeof` 做下标（如 `GetPGProcByNumber`），末尾追加也会错位 | 另开一块旁路数组存新字段 |
| 扩展分配或实现的结构与接口 | `IndexAmRoutine`、`TableAmRoutine`、`ArchiveModuleCallbacks`、解析节点 | 扩展按旧大小分配（如 `makeNode(IndexAmRoutine)`），内核读新字段就越界 | 原结构不动；新能力走旁路登记或 `_ext` 新函数 |
{.wide}

## 两级目标 {#levels}

| 等级 | 效果 | 要求 |
| --- | --- | --- |
| A：二进制兼容 | PGDG / Pigsty 现成扩展包直接可用 | 三类结构体变化全部按上表处理，签名零变化 |
| B：源码兼容 | 扩展不改代码，针对底座重编即可 | 只要求签名不删不改；布局可以变 |

Mimus 1 的底座要求等级 A。

## 代价 {#consequences}

- 补丁作者要多写兼容层：旧签名的包装、旁路数组、旁路登记，补丁会变长。
- 对上游分支的补丁做"只加不改"改写，等于维护一份与上游不同的版本，每次上游发版都要重新移植。Percona 部分改写量小（约 1–2 人日，见 [D5](/docs/design/tde/)）；OrioleDB 部分大。
- ABI 无害不等于行为无害。例如加载 `pg_tde` 后，传统的建存储接口会被禁用，见 [D5](/docs/design/tde/#consequences)。

## 未决 {#open}

- abidiff 门禁还没有放进 CI，白名单的格式也没定。
- 协议钩子里 `ClientSocket` 那一个字段要不要也去掉（改用全局变量），见 [D3](/docs/design/mysql-hook/#open)。
