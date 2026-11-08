---
title: "资源限制"
description: "网关与扩展的大小、内存、连接和输出限制。"
weight: 80
icon: fa-solid fa-gauge
---

网关限制用于约束 `pgredis` Go 进程内的请求帧、回复帧与 PostgreSQL 线协议接收缓冲；扩展限制用于约束 PostgreSQL 18 内部的临时工作区分配、共享内存环与会话状态表。两者均属于组件级准入阈值，不替代操作系统或 PostgreSQL 集群的总内存上限（如 `shared_buffers`、`work_mem` 或容器 cgroup 限制）。

## 网关缓冲限制 {#gateway}

{.wide}
| 资源项 | 启动参数 | 默认上限 |
| --- | --- | ---: |
| 单个请求 bulk 参数 | `-max-bulk-bytes` | `512 MiB`（`536,870,912` 字节） |
| 单条请求帧参数总字节数 | `-max-frame-bytes` | `1 GiB + 1 MiB`（`1,074,790,400` 字节） |
| 未完成认证连接的请求头（待 `AUTH`） | 内置硬限制 | 最多 `10` 个参数，单个 bulk 参数不超过 `16,384` 字节 |
| 完整线协议回复（含 `EXEC` 子数组） | `-max-reply-bytes` | `1 GiB + 1 MiB`（`1,074,790,400` 字节） |
| 跨连接共享的实时输入载荷与记账额度 | `-max-input-bytes` | `2 GiB`（`2,147,483,648` 字节） |
| 跨连接共享的实时输出载荷与工作区额度 | `-max-output-bytes` | `2 GiB`（`2,147,483,648` 字节） |
| 跨连接共享的 PostgreSQL 接收缓冲额度 | `-max-pg-read-bytes` | `2 GiB`（`2,147,483,648` 字节） |
| 单个 PostgreSQL 线协议消息体 | `-max-pg-message-bytes` | `1 GiB - 2 B`（`1,073,741,822` 字节） |

- **本地 `pgx` 读取预算补丁：** 执行 `make build` 时，`scripts/prepare_pgx.py` 会向 Go 数据库驱动应用 `patches/pgx-v5.11.0-read-budget.patch`，使网关在分配完整消息体内存之前先按 `-max-pg-message-bytes` 与共享的 `-max-pg-read-bytes` 预算执行准入检查。
- **提交后输出超限：** 写入语句可能已在 PostgreSQL 内提交，但随后生成的回复因超出 `-max-reply-bytes` 或 `-max-output-bytes` 被网关拒绝。遇到连接关闭或输出额度错误的客户端必须将该次写入按[结果未知（`UNKNOWN`）](/docs/redis/reference/transactions/#unknown)处理。

## 扩展工作区与会话限制 {#extension}

{.wide}
| 组件 | 默认上限 | 超限时的行为 |
| --- | ---: | --- |
| 单后端 C 临时工作区与回复预算 | `2 GiB` | 抛出 PostgreSQL 错误并回滚当前语句或保存点。 |
| 预加载共享内存预算（`shared_preload_libraries`） | `2 GiB` | 限制跨后端共享结构的内存分配总量。 |
| `MONITOR` 共享内存环形缓冲区 | `4 MiB` / `4,096` 条记录 | 游标落后于环首的慢速 `MONITOR` 连接会被标记失效并断开。 |
| 单客户端 Pub/Sub 排队消息 | `1 MiB` / `1,024` 帧 | 将该订阅会话标记为失败并关闭客户端连接。 |
| 全局保留的 Pub/Sub 排队数据总量 | `64 MiB`（`4,096` 会话、`16,384` 订阅） | 拒绝超限发布或新订阅，并将溢出的订阅路由标记为失败。 |

在执行 `SET ... GET` 与 `GETSET` 时，C 扩展会在存储层消费完新值临时副本后立即释放该副本，随后再构造旧值回复，从而在默认 2 GiB 单后端预算内支持完整的 512 MiB 新旧值替换。

## 变更计数后台合并 {#mutation-counter}

`pg_redis` 使用按后端拆分的计数行记录逻辑键值变更，避免并发写入在单行序列上产生锁竞争：

- 当计数表达到 64 行后，后台维护 worker 每轮最多锁定 64 条未被占用的计数行，将其计数值累加合并到保留行中，保持 SQL `SUM` 总和不变。
- 正被活跃事务或两阶段预备事务（`PREPARE TRANSACTION`）锁定的行会自动跳过；若单批总和超过 `bigint` 上限，则整批保持原状。
- 后台合并仅限制单轮清理修改的行数，历史死元组的空间回收仍由标准 PostgreSQL `VACUUM` 完成。

## 已验证的 512 MiB 容量基线 {#evidence}

在 Linux 环境（提交 `3fc740ca5`，2026-10-15，4 CPU、8 GiB 内存、无 swap，PostgreSQL 18.6）中，安装版网关与扩展已在 `native` 与 `redis-acl` 两种认证模式、RESP2 与 RESP3 两种协议下通过完整的 512 MiB 字符串套件：

- 逐字节校验了 16 次大值写入与替换请求（`SET`、`SET ... GET`、`GETSET`）、24 次大值回复、32 次直接 SQL 状态观测，以及 PostgreSQL 正常重启后的读取验证，全程无 OOM。
- 上述 512 MiB 测试键均未设置过期时间；带有限 TTL 的大值崩溃恢复以及多客户端并发 512 MiB 流式读写仍需独立评估。当前性能与测试覆盖范围见[状态页](/docs/redis/status/)。
