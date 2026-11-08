---
title: "持久化与复制的范围"
description: "为什么由 PostgreSQL WAL 取代 AOF、RDB 与 Redis 复制。"
weight: 20
icon: fa-solid fa-floppy-disk
---

## 决策 {#decision}

在 pgredis 中，PostgreSQL WAL、检查点、物理与逻辑备份（`pg_basebackup`、`pg_dump`/`pg_restore`）以及 PostgreSQL 流复制是唯一的持久化与高可用机制。Redis 原生文件持久化（AOF、RDB、`SAVE`、`BGSAVE`、`BGREWRITEAOF`、`DEBUG RELOAD`）与 Redis 复制协议（`REPLICAOF`、`SLAVEOF`、`SYNC`、`PSYNC`）不在产品范围内。

## 上游测试用例的范围冲突 {#conflicts}

对官方 Redis 7.2.4 的 39 个测试文件（1,914 个必测用例）的审计显示，其中 55 个混合用例在检验普通数据语义的同时调用了 Redis 原生持久化或复制机制：

| Redis 原生机制 | 涉及的上游用例数 |
| --- | ---: |
| `SYNC`、`REPLICAOF` 或外部 Redis 副本 | 17 |
| AOF 文件、`BGREWRITEAOF` 或 AOF 启动加载器 | 20 |
| `DEBUG RELOAD`（原地导出并重新加载 RDB） | 12 |
| `BGSAVE` 子进程或后台保存期间的 rehash 行为 | 1 |
| RDB 启动配置 | 1 |
| 接受并持久化非空 `save` 策略 | 4 |

由于 pgredis 将所有键存储在 PostgreSQL 表中，而不是带 RDB/AOF 文件的内存堆中，遇到这些命令时会明确返回不支持错误，而不会伪造无操作的成功回复。

## 混合用例的验证方式 {#handling}

1. **保留原始官方测试计数：** 官方 Redis 7.2.4 测试文件在不修改 Tcl 测试体、不静默跳过断言的前提下直接运行。当测试文件触发 `DEBUG RELOAD`（如 `unit/type/list`）或 AOF/副本准备步骤（如 `unit/type/stream` 与 `unit/type/stream-cgroups`）时，对应的失败或中止原样保留在官方矩阵统计中。
2. **提取并验证普通数据义务：** 针对这 55 个混合用例，`tests/differential/retained-scope-obligations.json` 将其中包含普通数据、TTL、编码、队列、Stream、`DUMP`/`RESTORE` 与配置断言的 24 组用例映射到 PostgreSQL 恢复测试（正常重启、立即停机 WAL 恢复与 `pg_dump`/`pg_restore` 逻辑恢复）。
3. **严格区分结论边界：** 通过 PostgreSQL 重启与 WAL 恢复套件（例如提交 `e8cb31f5` 上通过 `246,784` 项断言的混合数据集恢复测试）证明的是 Redis 数据类型在 PostgreSQL 存储层中的持久性，不宣称兼容 Redis AOF、RDB 文件加载器或 Redis 复制协议。
