---
title: D10 版本节奏：先 OpenHalo 18，再 Mimus 18，再 PG 19
description: 一步一步来：先产出基于 PG 18.6 的 OpenHalo 18 并钉为基线，Mimus 在它之上继续；跟 PG 19 时不等 Babelfish 和 OrioleDB。
weight: 100
icon: fa-solid fa-timeline
---

| 状态 | 日期 | 适用 |
| --- | --- | --- |
| 已采纳 | 2026-11-08 | OpenHalo 18、Mimus 18、Mimus 19 |

## 背景 {#context}

讨论到这里有一个现实问题：要不要先把各个分支跟到 PG 18？截至 2026-11-07，Pigsty 里各内核分支的大版本是：

| 分支 | PG 大版本 |
| --- | --- |
| OrioleDB、`pg_tde`（Percona）、IvorySQL | 18 |
| SQL Server（Babelfish 模板）、PolarDB | 17 |
| MySQL（openHalo） | 14 |

同时 PostgreSQL 19 已经到 RC1，GA 在即。

## 决定 {#decision}

1. **先做 OpenHalo 18**：PG 18.6 + 协议钩子 + `aux_mysql`。让需要单独使用 MySQL 兼容内核的用户有一个 18 版本，同时把以后 Mimus 要维护的东西提前理顺。它在 `pgsty/openhalo` 仓库里钉为基线：
   - `master` 与 tag `v18.6` 是 OpenHalo 18；
   - 原来基于 PG 14 的版本保留在分支 `pg14` 与 tag `v1.0-pg14`，并已追平 openHalo 上游。
2. **Mimus 18 在 OpenHalo 18 之上继续**：加 Percona 补丁、集成网关，见[路线图](/docs/intro/roadmap/#mimus-1)。
3. **PG 19 GA 后几周内跟进 Mimus 19。** 不等 Babelfish 和 OrioleDB：它们不在 Mimus 1 里，而且截至 2026-11-07 都还没有 PG 19 分支。

## 依据 {#evidence}

- **钩子补丁跟大版本的成本很低。** 打到 19rc1 只有 1 处冲突，改 1 行，回归 239/239。
- **`pg_tde` 补丁已跟到 19。** Percona 的 19 分支在 2026-10-14 跟到 19rc1，补丁栈与 18 相同。
- **MySQL 扩展是跟大版本的主要工作量。** `aux_mysql` 针对 19rc1 编译报 47 个错误，大约 20 处 API 变化，集中在语法文件、扫描器和从 PostgreSQL 移植来的代码里。
- **薄底座的年度维护量（研究粗估）：**
  - 每个小版本 1–2 人日，每年约 4 次；
  - 每个大版本：钩子约 0.5 人日，扩展编译修复 2–4 人日，测试与语义回归 1–2 周；
  - 合计每年约 3–5 人周。这不含 MySQL 兼容本身的功能开发。

## 代价 {#consequences}

- **`v18.6` 还不是稳定版本。** 2026-11-07 的对抗审查结论是它不能作为发布基线，至少有四项阻断：
  - 分区父表执行 `ALTER TABLE … AUTO_INCREMENT` 导致后端崩溃；
  - 自增值会倒退；
  - 并发显式插值出现序列锁死锁；
  - 默认自动创建扩展的后台进程与恢复操作竞争。

  修复在进行中，以 `pgsty/openhalo` 仓库为准，见 [MySQL](/docs/mysql/)。
- **钉死基线意味着基线上的已知缺陷要在基线上修**，而不是留到 Mimus 里再解决。
- **Mimus 19 可能先于 SQL Server 兼容到来。** 如果 Babelfish 以后进 Mimus 2，它的 PG 19 版本要等 Babelfish 发布 PG 19 分支。

## 未决 {#open}

- OpenHalo 18 什么时候可以视为稳定：取决于阻断问题的修复与复审。
- 稳定之后是否单独发布软件包。已有 RPM 配方（`openhalodb-18`），软件包尚未发布。
