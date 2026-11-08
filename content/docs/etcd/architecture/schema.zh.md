---
title: "表结构"
description: "etcd schema 的七张表及其内容。"
weight: 30
icon: fa-solid fa-table
---

`pg_etcd` 在每个租户数据库中安装 `etcd` schema。七张持久化表均为记录 WAL 的普通 PostgreSQL 表。扩展 SQL 安装脚本定义的表结构版本为 `2`（`schema_version = 2`），而 JSONB 请求封装使用内部 SQL ABI 版本 `1`。

## 数据表 {#tables}

| 表 | 内容与不变量 |
| --- | --- |
| `etcd.meta` | 用于串行化的唯一一行（`singleton = true`），保存当前修订号 `R`、压缩修订号 `C`、历史下界 `F`、当前 `anchor_generation`、`cluster_id`、`member_id` 和 `schema_version` |
| `etcd.kv` | 当前存活的二进制键值对（`key`、`value`、`create_revision`、`mod_revision`、`version`、`lease_id`） |
| `etcd.events` | 按 `(revision, sub)` 排序的变更日志，保存事件类型（`PUT` 或 `DELETE`）、当前元组字段及完整的旧元组（`prev_*`） |
| `etcd.revision_manifest` | 单个完整修订的汇总清单（`revision`、`event_count`、`tail_bytes`、`watch_bytes`） |
| `etcd.history_anchor` | 历史下界 `F` 处的完整存活键基线，按代次（`generation`）组织 |
| `etcd.leases` | 租约持久事实（`lease_id`、128 位授予代次 `grant_hi`/`grant_lo`、`granted_ttl_sec`、`renew_seq`、`attached_keys`、`revoke_bytes`） |
| `etcd.publication_barrier` | 写入 WAL 的单行计数器（`singleton = true`、`seq`），在需要认证的状态观察后递增 |
{.wide}

键和值使用 `bytea`。修订号和租约 ID 字段使用 `bigint`。集群 ID 和成员 ID 使用 8 字节 `bytea`（`cluster_id`、`member_id`），完整保留无符号 64 位 etcd 身份标识，避免有符号整数溢出。

`etcd.kv` 主键使用 PostgreSQL 二进制 `bytea` 排序，键长度为 `1` 到 `2,048` 字节。非零 `lease_id` 上的部分索引（`etcd_kv_lease_idx`）用于查找挂载键与租约撤销。`etcd.events` 上的 `(key, revision DESC, sub DESC)` 索引（`etcd_events_key_rev_sub_idx`）用于历史 `Range` 重建。

## 修订与事件不变量 {#invariants}

`etcd.meta` 的初始元数据为 `R = 1`、`C = -1`、`F = 0`、`anchor_generation = 0`。元数据行负责串行化修订分配，不使用 PostgreSQL `SEQUENCE` 或 `BIGSERIAL`。

一次数据变更会在同一事务内同时提交 `etcd.kv` 中的当前状态、`etcd.events` 中的完整事件，以及 `etcd.revision_manifest` 中的修订清单。清单行必须与事件数量及保守估算的 Tail/Watch 编码字节预算（`<= 8 MiB`）严格一致；`etcd._tail_v2` 读取修订时会重新核算这些值，发现不一致即拒绝返回。

`etcd.events` 中的 `DELETE` 事件在删除修订处保留墓碑（`is_delete = true`），同时记录完整的旧元组（`prev_present = true`、`prev_create_revision`、`prev_mod_revision`、`prev_version`、`prev_lease_id`、`prev_value`），其新 `create_revision`、`version` 和 `lease_id` 字段均为 `0`。历史 `Range` 重建据此遮蔽基线中的旧值，而 Watch 仍能投递删除事件及可选的 `prev_kv`。

`etcd.kv` 上的触发器（`etcd_kv_lease_ledger_trg`）与 `etcd.leases` 上的触发器为所有写入方维护精确的 `attached_keys` 数量和 `revoke_bytes` 撤销预算。协议路径在修改前预先检查这些上限，表级 `CHECK` 约束则在最后关头阻止任何破坏不变量的写入。

## SQL 接口 {#abi}

Go 网关通过精简的内部 SQL ABI 调用扩展：

| 入口函数 | 用途 |
| --- | --- |
| `etcd._abi()` | 返回扩展版本、表结构版本（`2`）、支持的 SQL ABI（`1`）、Tail ABI（`2`）、租约工作进程状态和编译上限 |
| `etcd._execute(req jsonb)` | 执行单次 KV、租约或诊断请求封装 |
| `etcd._tail_v2(after_rev bigint, max_events integer)` | 按 Tail ABI 2 读取下一个完整修订批次 |
| `etcd._publication_barrier()` | 递增 `etcd.publication_barrier.seq`，认证受控的状态观察 |
| `etcd.get`、`etcd.put`、`etcd.delete_range`、`etcd.txn`、`etcd.compact` | 复用同一套 C 请求引擎的 SQL 便捷封装函数 |
{.wide}

旧版 `etcd._tail` 和实验性 `etcd._lease_probe` 仅为冻结测试输入保留在 SQL 脚本中，当前 Watch 和 Lease RPC 路径不使用它们。

`etcd._execute` 的内部请求格式如下：

```json
{"abi":"1","method":"kv.put","request":{"key":"YQ==","value":"Yg==","lease":"0"}}
```

64 位整数在 JSONB 封装中编码为规范十进制字符串，二进制 `bytea` 字段使用带 `=` 填充的规范 RFC 4648 base64，布尔值保留 JSON 布尔类型，出现未知字段会明确报错。该封装属于网关与扩展之间的内部 SQL ABI，不是公开的 HTTP/JSON etcd 端点。完整函数签名见 [SQL 接口参考](/docs/etcd/reference/sql/)。

调用 `etcd._execute` 并收到返回行并不代表响应已可发布，调用方仍须完成无警告的同步 `COMMIT`。详见[事务与修订号](/docs/etcd/architecture/transactions/)。

## 权限与直接 SQL {#privileges}

安装扩展前必须先创建 `pgetcd_owner` 角色，且满足 `NOLOGIN`、`NOSUPERUSER`、`NOCREATEDB`、`NOCREATEROLE` 和 `NOREPLICATION`。扩展安装脚本将所有 `etcd` 表和函数的所有权赋予 `pgetcd_owner`，并撤销 `PUBLIC` 访问权限。

协议入口函数使用 `SECURITY DEFINER`、固定 `SET search_path = pg_catalog` 和带模式限定的表引用。网关运行角色只需 `etcd` schema 的 `USAGE` 权限以及批准入口函数（`_abi`、`_execute`、`_tail_v2`、`_publication_barrier`）的 `EXECUTE` 权限，严禁拥有扩展、继承 `pgetcd_owner` 或直接读写底层表。

直接对 `etcd.*` 表执行 DML 可能绕过协议预检、修订号排序和事件清单构造。请将这七张表视为扩展内部管理的状态。SQL 便捷封装函数（`etcd.get`、`etcd.put` 等）是遵循“每事务单次调用”规则的开发辅助接口，不是批量导入或回滚数据的通用 API。

源码：`extension/pg_etcd--0.1.0.sql`、`extension/pg_etcd.c`、`extension/pg_kvcore/revision_budget.c`。
