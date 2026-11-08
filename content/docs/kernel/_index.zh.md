---
title: 内核
description: "PostgreSQL 18 加协议钩子与存储层补丁，以及 ABI 规则与扩展兼容矩阵。"
weight: 20
icon: fa-solid fa-microchip
menus:
  main:
    identifier: docs-kernel
    parent: docs
    weight: 20
    params:
      icon: fa-solid fa-microchip
---

Mimus 内核遵守一条规则：**只加不改**。补丁可以加钩子、在内核私有结构体末尾加字段、加新函数；
不能重排公共结构体、改已有函数签名、改解析节点编号。守住这条规则，PGDG 与 Pigsty 现成的扩展包就能继续使用。

## 组成 {#composition}

| 部分 | 规模 | ABI 影响 | 是否进 Mimus 1 |
| --- | --- | --- | --- |
| 通用协议钩子 | 12 个文件，+357/−18 | `ClientSocket`（postmaster 内部结构）末尾加一个字段；不改签名；节点编号不变 | 是 |
| Percona 存储层补丁（供 `pg_tde`） | 约 650 行，20 个提交 | 一个内部结构体（`SMgrRelationData`）、两个函数签名（`heap_create`、`mdcreate`）；可改写为只加不改 | 是 |
| Babelfish 内核补丁 | 93 个头文件 | 31 处结构体变化，包括 `FuncExpr`、`ParseState`、`Port`；节点编号改变 | 只进 Mimus 2 |
| OrioleDB 补丁 | — | 23 处结构体变化、11 处签名变化、删除 1 个函数 | 否，独立 flavor |

测量方法：用 libabigail 的 `abidiff`，与相同 configure 参数编译的原生 PostgreSQL 18.6 / 18.4 比较。

## 各部分的来源 {#sources}

- 协议钩子与 `aux_mysql`：[github.com/pgsty/openhalo](https://github.com/pgsty/openhalo)，tag `v18.6`。
- `pg_tde`：Percona Server for PostgreSQL 补丁集与 [percona/pg_tde](https://github.com/percona/pg_tde)。
- Babelfish：[babelfish-for-postgresql](https://github.com/babelfish-for-postgresql)。
- OrioleDB：[orioledb/orioledb](https://github.com/orioledb/orioledb)。
