---
title: 用 pgEdge 搭建双主可写节点
linkTitle: 双主逻辑复制
description: 启动两个加载 Spock 5.0.15 的本地 Mimus 实例，建立双向订阅并验证 delta_apply 并发增量合并。
weight: 40
---

## 初始化两个可写节点 {#nodes}

在已安装 Spock 5.0.15 的 `/usr/mimus-19` 环境中，于本地 `5541`（`node_a`）和 `5542`（`node_b`）端口初始化两个开启逻辑 WAL 与提交时间戳的实例：

```sh
for p in 5541 5542; do
  initdb -D "/tmp/mimus-${p}" --auth-local=trust --auth-host=trust
  cat >> "/tmp/mimus-${p}/postgresql.conf" <<EOF
port = ${p}
wal_level = logical
track_commit_timestamp = on
output_plugin_libraries = 'pgoutput,spock_output'
max_worker_processes = 16
max_replication_slots = 10
max_wal_senders = 10
shared_preload_libraries = 'spock'
spock.conflict_resolution = 'last_update_wins'
spock.save_resolutions = on
spock.enable_ddl_replication = off
EOF
  pg_ctl -D "/tmp/mimus-${p}" -l "/tmp/mimus-${p}.log" start
  createdb -p "${p}" lab
done
```

## 创建节点、业务表与双向订阅 {#subscribe}

在两端创建开启 `delta_apply` 的同名账户表，注册 Spock 节点并建立双向复制订阅：

```sql
-- 在 5541 端口（node_a）执行
CREATE EXTENSION spock;
SELECT spock.node_create('node_a', 'host=127.0.0.1 port=5541 dbname=lab');

CREATE TABLE public.accounts (
    id      integer PRIMARY KEY,
    balance integer NOT NULL
);
ALTER TABLE public.accounts ALTER COLUMN balance
    SET (log_old_value = true, delta_apply_function = spock.delta_apply);
INSERT INTO public.accounts VALUES (1, 100);
SELECT spock.repset_add_table('default', 'public.accounts');
```

```sql
-- 在 5542 端口（node_b）执行
CREATE EXTENSION spock;
SELECT spock.node_create('node_b', 'host=127.0.0.1 port=5542 dbname=lab');

CREATE TABLE public.accounts (
    id      integer PRIMARY KEY,
    balance integer NOT NULL
);
ALTER TABLE public.accounts ALTER COLUMN balance
    SET (log_old_value = true, delta_apply_function = spock.delta_apply);
SELECT spock.repset_add_table('default', 'public.accounts');

SELECT spock.sub_create(
    'sub_from_a', 'host=127.0.0.1 port=5541 dbname=lab',
    replication_sets := ARRAY['default'],
    synchronize_structure := false,
    synchronize_data := true, forward_origins := '{}'
);
SELECT spock.sub_wait_for_sync('sub_from_a');
```

随后在 `node_a`（`5541`）上创建反向订阅，并将 `synchronize_data` 设为 `false`，避免初始数据回传：

```sql
SELECT spock.sub_create(
    'sub_from_b', 'host=127.0.0.1 port=5542 dbname=lab',
    replication_sets := ARRAY['default'],
    synchronize_structure := false,
    synchronize_data := false, forward_origins := '{}'
);
SELECT spock.sub_wait_for_sync('sub_from_b');
```

## 验证并发增量合并 {#delta}

在两个节点上分别执行余额增减（`node_a` 加 `30`，`node_b` 减 `15`），确认两端最终一致收敛为 `115`：

```sh
psql -X -p 5541 -d lab -c "UPDATE public.accounts SET balance = balance + 30 WHERE id = 1;"
psql -X -p 5542 -d lab -c "UPDATE public.accounts SET balance = balance - 15 WHERE id = 1;"
sleep 1
psql -X -p 5541 -d lab -c "SELECT 'node_a' AS node, id, balance FROM public.accounts;"
psql -X -p 5542 -d lab -c "SELECT 'node_b' AS node, id, balance FROM public.accounts;"
```

生产环境中的冲突裁决策略、复制监控与备库切换边界，请参阅 [pgEdge 手册](/zh/docs/spock/)。
