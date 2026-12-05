---
title: "建立两个可写节点"
description: "单向初始化数据，反向建立订阅，验证两端写入均可到达。"
weight: 10
---

## 准备实例 {#prepare}

在同一主机准备两个新的 Mimus 19.0.1 集群，A 使用回环端口 5541，B 使用 5542。两端安装配套 Spock 扩展及输出插件。**两端**均配置以下参数，已有的必要预加载项要合并保留。两个集群各用独立的数据目录和端口。重启后各建一个名为 `lab` 的数据库。如果分别部署在两台主机，应将回环地址换成对端可达的地址。

```ini
shared_preload_libraries = 'spock'
wal_level = logical
track_commit_timestamp = on
output_plugin_libraries = 'pgoutput,spock_output'
max_worker_processes = 24
max_replication_slots = 12
max_wal_senders = 12
spock.conflict_resolution = 'last_update_wins'
spock.save_resolutions = on
spock.enable_ddl_replication = off
```

配置 `pg_hba.conf` 和数据库服务账号的 libpq 凭据，允许两个服务端用指定的管理角色连接两端的 `lab` 库。示例角色为 `postgres`。以服务账号逐一验证两个 DSN 可用，重启后也能重新认证。分别用 `psql` 连接 A、B 的 `lab` 库，两端均安装扩展，再分别登记自己的节点。

```sql
-- A and B
CREATE EXTENSION spock;

-- A
SELECT spock.node_create('node_a',
    'host=127.0.0.1 port=5541 dbname=lab user=postgres');
-- B
SELECT spock.node_create('node_b',
    'host=127.0.0.1 port=5542 dbname=lab user=postgres');
```

## 定义表并复制初始数据 {#subscribe}

在**两端**创建相同的空表，设置列选项并加入复制集：

```sql
CREATE TABLE public.accounts (
    id integer PRIMARY KEY,
    label text,
    balance integer NOT NULL
);
ALTER TABLE public.accounts ALTER COLUMN balance
    SET (log_old_value = true, delta_apply_function = spock.delta_apply);
SELECT spock.repset_add_table('default', 'public.accounts');
```

只在 A 填入初始行。在 B 上订阅 A，确认读到初始行，再让 A 订阅 B。反向订阅跳过初始复制。空来源列表让节点只发送本地产生的变更。

```sql
-- A
INSERT INTO public.accounts VALUES (1, 'seed', 100);

-- B
SELECT spock.sub_create('from_a',
    'host=127.0.0.1 port=5541 dbname=lab user=postgres',
    replication_sets := ARRAY['default'], synchronize_structure := false,
    synchronize_data := true, forward_origins := '{}');
SELECT spock.sub_wait_for_sync('from_a');
SELECT * FROM public.accounts WHERE id = 1;

-- A
SELECT spock.sub_create('from_b',
    'host=127.0.0.1 port=5542 dbname=lab user=postgres',
    replication_sets := ARRAY['default'], synchronize_structure := false,
    synchronize_data := false, forward_origins := '{}');
SELECT spock.sub_wait_for_sync('from_b');
```

## 验证两端都能写入 {#write}

```sql
-- A
INSERT INTO public.accounts VALUES (2, 'from_a', 50);
-- B
SELECT * FROM public.accounts WHERE id = 2;
-- B, after seeing (2, from_a, 50)
UPDATE public.accounts SET label = 'from_b', balance = balance + 2 WHERE id = 2;
-- A
SELECT * FROM public.accounts WHERE id = 2;
```

每次读取都要等到目标行出现，再执行下一步。最终 A 应读到 `(2,from_b,52)`。分别查询 `SELECT subscription_name, status FROM spock.sub_show_status()`，两端状态都应为 `replicating`。本地提交可能先于对端看到新行。[运行与监控](/zh/docs/spock/operations/)
