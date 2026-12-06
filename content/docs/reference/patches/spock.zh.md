---
title: "200 / 201 · pgEdge"
description: "为冲突裁决与物理重放保留列旧值、提交时间和来源。"
weight: 30
aliases: ["/docs/patches/spock/"]
---

## 上游复制支撑 {#upstream}

200 引入 Spock 5.0.15 的 PG19 补丁 015、025、030、035、090。应用工作进程可以利用列旧值合并并发增量。当冲突裁决保留本地行、但仍需应用数值增量时，工作进程可写入新行版本并保留原提交时间和来源。上游 030 用单独的 `CommitTs/SUBTRANS_TS` WAL 记录（`0x20`）保存这段历史。[Spock 的 PG19 补丁](https://github.com/pgEdge/spock/tree/v5.0.15/patches/19)

## 恢复适配 {#replay}

201 在 `CREATE EXTENSION spock` 成功时登记集群要求。r4 的 201 将仍然有效的子事务提交时间和来源覆盖项写入同一事务的 `COMMIT` WAL 记录。恢复实例即使没有运行逻辑工作进程，配套内核也能重放这些信息。含旧 `0x20` 记录的归档须保留原版恢复环境。可写节点通过预加载扩展启用复制。启用前，应更新所有可能需要重放新记录的物理备库和 PITR 环境。明文 WAL 用 `pg_waldump` 诊断，加密 WAL 使用配套 `pg_tde_waldump` 和密钥。

建节点、处理冲突与判断回退边界，请读 [pgEdge 手册](/zh/docs/spock/)。
