---
title: D3 MySQL 兼容：协议钩子加扩展
description: 不把 openHalo 的 PG 14 内核整体移植到 PG 18，而是用一个 12 文件的通用协议钩子，把 MySQL 协议、语法和语义全部放进扩展。
weight: 30
icon: fa-solid fa-plug
---

| 状态 | 日期 | 适用 |
| --- | --- | --- |
| 已采纳 | 2026-11-07 | OpenHalo 18、Mimus 1 |

## 背景 {#context}

openHalo 1.0 把 MySQL 兼容直接写进了 PostgreSQL 14 内核：改了约 320 个内核文件，分叉了分析器和执行器，也改变了 ABI。Pigsty 里的 MySQL 兼容内核因此停在 PG 14。目标是让它跟上 PG 18，并且以后每个大版本都能跟。

## 决定 {#decision}

拆成两层：

1. **通用协议钩子**（内核补丁，12 个文件，+357/−18 行）。它只在"进程与客户端对话"的边界上开口子：额外监听端口、握手、认证、读命令、解析入口、结果编码、错误输出、参数状态上报、连接重置。补丁里没有任何 MySQL 专属代码，不改解析节点、系统表和扩展 ABI。
2. **扩展 `aux_mysql`**：MySQL 线协议、`caching_sha2_password` 认证、预编译语句与二进制协议、`autocommit=0` 与语句级回滚、MySQL 语法和语义，全部在这里。语法沿用 openHalo 的 MySQL 语法文件（约 2.4 万行），用脚本移植到 PG 18 的解析节点；脚本里每处替换都断言匹配次数，上游一变就报错。

语义差异靠 PostgreSQL 已有的机制实现：

- 改写原始解析树，替代 openHalo 分叉的分析器；
- `ProcessUtility_hook` 把 MySQL 的 DDL 翻译成 PG 命令；
- 触发器、函数、类型、操作符和带检测的类型转换。

代码与发布见 [github.com/pgsty/openhalo](https://github.com/pgsty/openhalo)。

## 考虑过的方案 {#options}

| 方案 | 结果 |
| --- | --- |
| 把 openHalo 1.0 整体 rebase 到 PG 18 | 否决：约 320 个内核文件的分叉，每个大版本都要重来一遍 |
| 复用 Babelfish 内核自带的协议接口 | 可行：在 Babelfish 6.2 上只需 2 个文件、+36/−5 行，回归 233/233，MySQL 测试全过。但 MySQL 因此绑定 Babelfish 内核及其 ABI |
| **自有的通用协议钩子**（采纳） | 打在原生 PG 18 上，与 Babelfish 无关；同一个补丁也能打在其他内核分支上 |

Babelfish 的 TDS 需要改大量内核，是因为它选择通过改解析节点和执行路径来实现 T-SQL 语义。MySQL 这边的内核改动能这么小，是因为语义全部放在扩展里；覆盖面目前也远小于 Babelfish 对 T-SQL 的覆盖。

## 依据 {#evidence}

- **回归**：PG 18.6 + 钩子，官方回归 231/231。
- **跨内核**：钩子在 IvorySQL 5.6（2 处小冲突）、OrioleDB（0 冲突）、Percona 18.4.2（0 冲突）上原样可打。Babelfish 6.2 走它自带的接口。四个内核上 MySQL 测试全部通过。
- **ABI**：abidiff 只报一处变化，postmaster 内部的 `ClientSocket` 末尾多了 `protocol_id`，函数签名零变化。对比 Babelfish 的协议框架：它把 `protocol_config` 插在 `Port` 中间，后面 30 个字段全部错位。扩展读 `MyProcPort->remote_host` 这类字段，在 Babelfish 内核上会读错。
- **跟大版本**：钩子补丁打到 PG 19rc1，12 个文件里 11 个直接应用，1 处冲突（`ProcessStartupPacket()` 少了两个参数），改一行后回归 239/239。

## 代价 {#consequences}

- **扩展每个大版本都要适配。** `aux_mysql` 针对 19rc1 编译报 47 个错误，大约 20 处 API 变化，例如 `ShmemInitHash` 和 `table_beginscan` 改了参数、扫描器去掉了几个字段、`bits8` 被移除、`ClusterStmt` 改名。粗估每个大版本：钩子约 0.5 人日，扩展编译修复 2–4 人日，测试与语义回归 1–2 周。
- **规则要守住。** 以后加深 MySQL 兼容，只能加钩子（全局函数指针），不能往已有解析节点里加字段；需要附加信息时用 `ExtensibleNode` 或旁路表。
- **兼容面有限，`v18.6` 也还不是稳定版本。** 2026-11-07 的对抗审查结论是 `v18.6` 不能作为发布基线，分区表自增导致后端崩溃等阻断问题待修，见 [MySQL](/docs/mysql/)。

## 未决 {#open}

- 是否把协议钩子提交给 PostgreSQL 上游：要等它在 Mimus 里站稳之后再考虑。
- 是否把它与 Babelfish 的协议接口合成一个，让 TDS 和 MySQL 走同一套钩子：研究估计内核侧约 100–200 行，只在 Babelfish 进底座时才有意义，见 [D6](/docs/design/babelfish-ivorysql/)。
- 要做到字面意义的零结构体变化，可以由 postmaster 在 fork 之前把协议号写进全局变量，子进程直接继承，不再占用 `ClientSocket`。这一点还没有实现。
