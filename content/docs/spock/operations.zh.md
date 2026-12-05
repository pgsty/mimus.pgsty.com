---
title: "冲突、监控与追赶"
description: "确定并发写入的收敛方式，诊断停滞的订阅。"
weight: 20
---

## 为多端写入选择策略 {#conflicts}

启用 `last_update_wins` 及提交时间跟踪后，普通列发生冲突时保留提交时间较晚的版本。各节点应同步时钟。较晚提交可能覆盖业务上有价值的修改，能划分写入键范围时应优先划分。更新和删除应有不可延迟的主键。两端独立序列可能发出同一编号，额外唯一约束也可能拒绝传入行。

[示例](/zh/docs/spock/two-nodes/)的 `balance` 列将旧值写入 WAL。Delta Apply 把远端增量加到当前本地值。双节点验证中，两端都从 100 开始，暂停应用期间分别提交加 7 和加 13 的更新，恢复后两端均为 120。普通文本列保留胜出写入方的值。该策略适合可相加的量，余额不得透支等业务约束仍需单独验证。[Spock 冲突处理](https://github.com/pgEdge/spock/blob/v5.0.15/docs/conflicts.md)

## 分别观察两个方向 {#monitor}

```sql
SELECT subscription_name, status FROM spock.sub_show_status();
SELECT slot_name, active, confirmed_flush_lsn,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
FROM pg_replication_slots WHERE plugin = 'spock_output';
SELECT relname, conflict_type, conflict_resolution, local_timestamp, remote_timestamp
FROM spock.resolutions ORDER BY id DESC LIMIT 10;
SELECT count(*) FROM spock.exception_log;
```

订阅状态反映接收端情况；提供端复制槽显示消费者是否连接，以及保留了多少 WAL。产生已知写入，连续观察 LSN 是否前进。开启 `save_resolutions` 后可在 `spock.resolutions` 查看已裁决冲突，失败的应用操作应结合异常表与服务端日志诊断。最后在两端核对行值。

集成验证中，订阅端短暂停机，重启后从保留的 WAL 追平。遇到停滞，应检查连通性、接收端日志、槽是否有效、两端表定义和剩余磁盘空间。诊断期间保留还需使用的复制槽。槽失效或所需 WAL 已丢失时，可能要重新取得一致副本；重新初始化之前要确定权威副本并核对两端已提交的写入。

## 变更表结构 {#ddl}

本例关闭自动 DDL 复制，两端手工建立相同对象。变更表结构前先暂停两端写入，等待订阅追平，再协调实施。临时表和无日志表不参与复制。方言特有的 DDL、序列分配和多订阅并发恢复，需纳入业务自己的演练。[Spock 限制](https://github.com/pgEdge/spock/blob/v5.0.15/docs/limitations.md)

上游 6.0 手册中的 `spock.node_report()` 和 `spock.event_history_size` 属于新版监控接口。Mimus 5.0.15 的扩展 SQL 和参数表不含这两个接口。在本版使用上面的 `spock.sub_show_status()` 和复制槽查询。[上游 6.0 监控变更](/zh/docs/spock/upstream/spock/spock-release-notes/#node-monitoring)
