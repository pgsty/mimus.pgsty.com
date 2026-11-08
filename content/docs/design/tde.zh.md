---
title: D5 透明加密：自带 Percona 补丁
description: pg_tde 需要的内核接口没有进上游，PG 19 确定没有，PG 20 可能性也低；Mimus 自带 Percona 补丁，并改写为只加不改。
weight: 50
icon: fa-solid fa-lock
---

| 状态 | 日期 | 适用 |
| --- | --- | --- |
| 已采纳（改写未做） | 2026-11-07 | Mimus 1 起 |

## 背景 {#context}

Percona 的 `pg_tde` 透明加密依赖 Percona Server for PostgreSQL 的一组内核补丁。Mimus 想让透明加密成为可加载的能力，要回答两个问题：这组补丁会不会被上游吸收，从而不必自带？自带的话，它对 ABI 有多大影响？

## 决定 {#decision}

- Mimus 自带这组补丁，不等上游。
- 补丁拆成四个独立部分，分别跟踪上游去向。
- 把其中破坏 ABI 的两处签名和一处结构体布局改写为只加不改，使 abidiff 结果降到零。

## 补丁的四个部分 {#parts}

以 Percona 18.4.2 为准，与官方 18.4 逐文件比较，不含测试约 +650/−250 行：

| 部分 | 内容 | pg_tde 用它做什么 | ABI 性质 |
| --- | --- | --- | --- |
| 可扩展存储管理器 | `f_smgr` 公开，`smgr_register()` 动态注册，新增 `SMgrId` | 注册一个加密的存储管理器 | 新增接口无害；`SMgrRelationData` 尾部内部字段有变化 |
| 建存储时传入旧文件位置 | `mdcreate`、`heap_create` 加参数；新增 `*_percona` 系列函数 | 改写表时新文件继承旧文件的密钥 | **仅有的两处签名破坏** |
| AIO 回调注册 | 回调表上限改为 15，新增注册函数 | 异步读完成后解密 | 只影响内核内部数组 |
| WAL 段读写钩子 | 新头文件 `xlog_smgr.h`：`seg_read`、`seg_write` | WAL 加密 | 纯新增 |
{.wide}

另有版本串和 API 版本号等标识，纯新增。Percona 在 18.6.1 和 19rc1 上用的是同一套 20 个提交，补丁本身很稳定。

## 考虑过的方案 {#options}

- **等上游。** 不采用，理由见下一节。
- **只用不依赖补丁的表访问方法方案。** `pg_tde` 早期有一个可在社区版上运行的 `tde_heap_basic`，加密表和这些表的 WAL，但不加密索引。它在 RC 版（2025-03）因安全风险和性能被弃用，当前 2.2.2 源码里已经没有它。不可行。
- **自带补丁**（采纳）。

## 依据：上游现状 {#evidence}

截至 2026-11-07：

- **PG 19 确定没有。** 19rc1 中相关头文件（`smgr.h`、`md.h`、`catalog/storage.h`、`heap.h`、`aio.h`）与 18.4 相比只改了版权年份。
- **上游唯一在走的入口**是 commitfest 条目 [#5616 Extensible storage manager API](https://commitfest.postgresql.org/patch/5616)：
  - 补丁到 v6（2026-02），由 Percona 提交，包含存储管理器注册与 AIO 回调注册；
  - 停在已关闭的 PG19-Final commitfest，状态 "Needs review"；
  - 没有 committer 认领，CFBot 从 2026-03 起显示需要 rebase，也没有移进 PG 20 的 commitfest。
- **WAL 钩子从未提交。** Percona 自己认为它不适合进核心，倾向在核心里做逐记录的 WAL 加密。
- **committer 的意见**集中在实现方式，而不是方向：
  - 不愿给存储管理器再加一层间接寻址，倾向固定上限的静态表；
  - 要与 AIO 的回调契约一起设计；
  - 如果现有存储管理器接口不够灵活，就去改进它，而不是加一组钩子。
- **判断：** PG 20 的可能性低（存储管理器注册"低"，WAL 钩子"很低"）。PG 21 及以后要看社区选哪条路：核心内置 TDE，还是开放扩展点。2026 年 PGConf.dev 上 Percona、EDB、Cybertec 讨论过在核心里统一实现 TDE，但截至目前没有补丁上邮件列表。

## 代价 {#consequences}

- **长期自带一组补丁。** 每个小版本约 1–2 人日，可以直接跟 Percona 的稳定分支。
- **ABI 无害不等于行为无害。** 加载 `pg_tde` 后，Percona 内核会禁用传统的建存储接口（`RelationCreateStorage`、`smgrcreate`、`index_create`）。凡是自己建存储的表访问方法都必须改用新接口，否则建表报错：
  - OrioleDB：研究中已实测，需要改 3 处调用；
  - TimescaleDB、Citus 列存：依据 Percona 的提交说明，没有实测。

  扩展生态测试（[D9](/docs/design/extensions/)）**没有预加载 `pg_tde`**。"现成扩展包在 Percona 内核上可用"只在不加载 `pg_tde` 时成立。
- **存储管理器是单例。** `pg_tde` 发现已有别的存储管理器时直接报 FATAL。将来如果要再引入压缩、分层存储这类存储管理器扩展，需要上游 v6 那种存储管理器链，Percona 的补丁没有带这一块。
- **将来可能迁移。** 如果上游走"核心内置 TDE"，`pg_tde` 加密的数据要迁移到核心实现，没有现成的原地转换路径（推断）。

## 未决 {#open}

- **只加不改的改写没有动手。** 设计是：
  - `SMgrRelationData` 原布局不动，各存储管理器的私有数据追加在末尾；
  - `mdcreate`、`heap_create` 恢复旧签名，新增 `_ext` 版本；
  - WAL 钩子单独成一个补丁，标明"预计被核心 WAL 加密取代"。最小验证方法：改完后用 abidiff 与原生 PG 比较，应为零变化。
- **传统建存储接口被禁用这件事怎么处理**，有两种做法：要么把新接口推成唯一接口并通知生态，要么在底座里让旧接口转发到新接口。后者需要确认 `pg_tde` 的加密决策不受影响。
- **是否在 CF #5616 上参与审阅或 rebase**，作为又一个公开使用方帮助它推进。这样做成本不高，但最早也只影响 PG 20。
