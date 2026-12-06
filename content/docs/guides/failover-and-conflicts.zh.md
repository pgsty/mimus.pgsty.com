---
title: 冲突裁决与备库切换
linkTitle: 冲突与容灾切换
description: 为 Spock 双向逻辑复制选定确定性冲突规则，监控订阅应用状态，并演练物理备库接管。
weight: 40
---

## 选定确定性冲突裁决规则 {#policies}

异步多主复制允许两个节点在收到对方变更前各自本地提交对同一行的修改。将表加入 `spock` 复制集之前，必须在所有节点开启 `track_commit_timestamp = on`，并按业务语义选定冲突规则：

- **最后写入胜出（`last_update_wins`）**：依据提交时间戳裁决并发 `INSERT` / `UPDATE`；Mimus 内核第 `200` / `201` 层将存活子事务时间戳写入 `COMMIT` WAL 记录，确保物理备库重放后持有完全一致的时间戳。
- **差值合并（`spock.delta_apply`）**：针对计数器、账户余额等可交换数值列，为列设置 `log_old_value = true` 与 `delta_apply_function = spock.delta_apply`，将两端增量自动叠加。
- **全局唯一主键**：切勿在多主节点上共用同一起始值的普通自增序列，应改用分段步长序列、UUID 或 pgEdge [Snowflake](/zh/docs/spock/upstream/snowflake/) 扩展。

## 监控订阅进度与冲突记录 {#monitoring}

在每个可写节点定期巡检订阅状态、复制槽积压字节数以及冲突裁决日志：

```sql
SELECT subscription_name, status FROM spock.sub_show_status();
SELECT slot_name, active, confirmed_flush_lsn,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
  FROM pg_replication_slots WHERE plugin = 'spock_output';
SELECT relname, conflict_type, conflict_resolution, local_timestamp, remote_timestamp
  FROM spock.resolutions ORDER BY id DESC LIMIT 10;
```

更多排障细节见 [pgEdge 冲突策略与日常监控](/zh/docs/spock/operations/)。

## 演练物理备库接管 {#failover}

当多主逻辑节点各自下挂本地物理高可用备库时：

- 所有物理备库都必须运行包含第 `201` 层（或完整 `401` 层）的同版本 Mimus 内核，才能重放子事务冲突裁决产生的扩展 `COMMIT` WAL；原生社区 PostgreSQL 二进制无法重放此类日志。
- 演练故障接管前，先在备库配齐同套密钥提供者并核对逻辑复制槽推进点，详见 [pgEdge 恢复与接管边界](/zh/docs/spock/recovery/)。
