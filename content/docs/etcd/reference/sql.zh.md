---
title: "SQL ABI"
description: "网关调用的函数及其所需授权。"
weight: 20
icon: fa-solid fa-database
---

SQL ABI 是 Go 网关 `pgetcd` 与 C 扩展 `pg_etcd` 之间的调用契约（`pg_kvcore` 是编译进 `pg_etcd.so` 的内部 C 模块，不是第二个扩展）。网关通过 `pgx` 连接池将 etcd v3 protobuf 请求转换为 JSONB 函数调用。

## 扩展边界与角色授权 {#boundary}

| SQL 函数 | 签名 | 用途 |
| --- | --- | --- |
| `etcd._abi` | `etcd._abi() RETURNS jsonb` | 返回 SQL ABI 版本、schema 版本、能力集与字节/基数上限 |
| `etcd._execute` | `etcd._execute(request jsonb) RETURNS jsonb` | 执行单个逻辑 KV、租约或 `diag.status` 请求 |
| `etcd._tail_v2` | `etcd._tail_v2(after_revision bigint, max_envelope_bytes integer) RETURNS jsonb` | 为 Watch 读取 `> after_revision` 的下一个完整修订及其清单 |
| `etcd._publication_barrier` | `etcd._publication_barrier() RETURNS void` | 在启动校验或独立探针中写入记 WAL 的发布屏障 |
{.wide}

扩展同时提供 SQL 便捷包装函数（`etcd.get`、`etcd.put`、`etcd.delete_range`、`etcd.txn`、`etcd.compact`），并保留旧版 `etcd._tail` 与实验性 `etcd._lease_probe` 供内部测试使用。不要将这些辅助或探针函数授权给网关角色。

权限隔离规则：

- `pgetcd_owner`（`NOLOGIN NOSUPERUSER`）拥有 `etcd` schema、全部 7 张基础表以及 `SECURITY DEFINER` 入口函数。
- 安装扩展时会撤销 `PUBLIC` 在 `etcd` schema 及所有对象上的默认权限。
- 租户网关角色（如 `pgetcd_demo_gateway`）仅被授予数据库的 `CONNECT`、`USAGE ON SCHEMA etcd` 以及上表四个函数的 `EXECUTE` 权限，没有任何基础表的直接读写权限。
- 所有公开 C 入口函数均为 `VOLATILE PARALLEL UNSAFE SECURITY DEFINER`，固定 `search_path = pg_catalog, etcd, pg_temp`，并通过参数化 SPI 执行内部 SQL。

## JSONB 请求与响应格式 {#envelope}

每次 `_execute` 调用传入一个不超过 `2 MiB` 的 JSONB 对象：

```json
{
  "abi": "1",
  "method": "kv.put",
  "request": {
    "key": "YQ==",
    "value": "AAE=",
    "lease": "0"
  }
}
```

依赖存储状态的成功响应格式如下：

```json
{
  "abi": "1",
  "status": "ok",
  "header": {
    "revision": "2",
    "cluster_id": "18446744073709551615",
    "member_id": "1",
    "raft_term": "0"
  },
  "response": {},
  "publication": "requires_commit",
  "certification": "performed"
}
```

编码规则：

- 所有 `int64` 与 `uint64` 字段均编码为规范十进制字符串（禁止前导零、`+`、`-0`、科学计数法或空白字符）。`cluster_id` 与 `member_id` 完整保留无符号 64 位整数范围。
- 字节数组（`key`、`range_end`、`value`）使用带 `=` 填充的规范 RFC 4648 base64；扩展会对解码后的字节重新编码，以拒绝非规范填充位。
- 布尔值保持 JSON 布尔类型，枚举使用上游 protobuf 名称（`Compare` 枚举额外接受 `int32` 数值以兼容上游行为）。未知字段直接报错拒绝。
- 依赖存储状态的结果（包括 `"status": "ok"` 以及 `compact_revision`、`future_revision`、`resource_exhausted`、`lease_not_found`、`lease_already_exists` 等状态错误）都带有 `"publication": "requires_commit"` 与 `"certification": "performed"` 及观测到的 `header`。不读取存储的静态校验错误（`invalid_argument`、`unimplemented`、`lease_ttl_too_large`）返回 `"publication": "none"`。

## 支持的 `_execute` 方法 {#methods}

| 方法名 | 请求字段 | 说明 |
| --- | --- | --- |
| `kv.range` | `key`、`range_end`、`limit`、`revision`、`sort_order`、`sort_target`、`serializable`、`keys_only`、`count_only`、`min_mod_revision`、`max_mod_revision`、`min_create_revision`、`max_create_revision` | `8 MiB` 响应预算（`p2-kv-response-v1`） |
| `kv.put` | `key`、`value`、`lease`、`prev_kv`、`ignore_value`、`ignore_lease` | 写入键解码后上限为 `2,048` 字节 |
| `kv.delete_range` | `key`、`range_end`、`prev_kv` | 空删除不分配修订号 |
| `kv.txn` | `compare`、`success`、`failure` | 最大嵌套深度 `8`；两个分支的比较与操作总数上限 `128` |
| `kv.compact` | `revision`、`physical` | 仅支持逻辑压缩；`physical=true` 返回 `unimplemented` |
| `lease.grant` | `ID`、`TTL` | `TTL < 2` 归一化为 `2`，上限 `9,000,000,000` 秒；`ID = 0` 自动分配正整数 ID |
| `lease.revoke` | `ID` | 同一事务内原子删除绑定键并生成对应的 `DELETE` 事件 |
| `lease.keep_alive` | `ID` | 推进租约续期序号；租约不存在时返回 `TTL = 0` |
| `lease.time_to_live` | `ID`、`keys` | 租约不存在时返回 `TTL = -1`；`keys=true` 受 `2 MiB` 普通租约响应预算限制 |
| `lease.leases` | `{}` | 列出最多 `1,024` 个活动租约 |
| `diag.status` | `{}` | 返回 `ready`、`primary`、`lease_ready`、`not_ready_reasons`、`restore_generation`、`storage_bytes` 与持久化身份 |
{.wide}

## 事务契约 {#transactions}

每个网关请求都在主库上以单个顶层 `READ COMMITTED` 事务执行，并强制开启 `synchronous_commit = on`：

```sql
BEGIN ISOLATION LEVEL READ COMMITTED;
SET LOCAL synchronous_commit = on;
SELECT etcd._execute($1::jsonb);
COMMIT;
```

- **先锁 `meta` 再取新快照**：扩展首先锁住 `etcd.meta` 的唯一一行（`FOR UPDATE`），完成该 SPI 锁命令后，在锁等待结束点注册全新快照。
- **单次请求共享单一修订号**：`Txn` 的所有比较条件均基于锁后初始快照求值；选中分支内的子操作按序执行，后续子操作可以读到同一 `Txn` 先前子操作的写入。单次 `_execute` 调用产生的所有 KV 变更共享同一个新修订号 `R + 1`，事件坐标为连续的 `(R + 1, sub)`。
- **无变更与回滚不消耗修订号**：只读查询、空 `DeleteRange`、`Compact`、纯租约操作（`Grant`、`KeepAlive`、`TimeToLive`、`Leases` 或撤销未绑定任何键的空租约）以及回滚事务均不递增 KV 修订号。
- **严格事务守卫**：扩展明确拒绝 `READ UNCOMMITTED`、`REPEATABLE READ`、`SERIALIZABLE`、备库/恢复会话（`pg_is_in_recovery()`）、子事务（`SAVEPOINT`）、同一 PostgreSQL 事务内的第二次公开 ABI 调用，以及两阶段提交（`PREPARE TRANSACTION`）。

## 认证发布边界 {#publication}

`"certification": "performed"` 仅表示扩展在获取快照后已经生成了所需的 WAL（实际表数据变更，或在只读、空操作、`_tail_v2` 和状态错误路径上更新了 `etcd.publication_barrier`），并不代表事务已经提交成功。

网关在内存中缓冲完整响应，只有当 `COMMIT` 正常返回且没有任何同步复制等待被取消的警告时，才会把响应发给 gRPC 客户端。若 `COMMIT` 报错、超时、被取消或连接中断，网关会丢弃缓冲响应且绝不自动重放。详见[事务与发布](/docs/etcd/architecture/transactions/)。

## 启动 ABI 检查 {#checks}

网关在打开客户端监听端口前，会调用 `SELECT etcd._abi()` 与 `diag.status` 校验：

- `sql_abi = "1"`、`schema_version = "2"` 与 `tail_abi = "2"`。
- 资源配置 `p1-revision-v1`（单个完整修订上限 `8 MiB` / `4,096` 个事件）与 `p2-kv-response-v1`（`max_kv_response_bytes = "8388608"`）。
- `max_write_key_bytes = "2048"`、`max_lease_response_bytes = "2097152"`、`max_leases_per_database = "1024"` 与 `max_databases = "8"`。
- 数据库中持久化的 `cluster_id`、`member_id`、`database_name` 以及 `lease_ready = true`。
