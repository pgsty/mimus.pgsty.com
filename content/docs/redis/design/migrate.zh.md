---
title: "MIGRATE 连接"
description: "MIGRATE 如何连接另一台服务器，以及当前的限制。"
weight: 30
icon: fa-solid fa-truck-arrow-right
---

`MIGRATE` 在源端持有 PostgreSQL 事务的同时，通过 TCP 将键迁移或复制到目标 Redis 或 pgredis 实例。

## 连接阶段与写入阶段错误判定 {#decision}

Redis 7.2.4 根据初次非阻塞 `connect()` 系统调用的返回结果来区分 `MIGRATE` 的套接字错误阶段：

- 一旦初次 `connect()` 直接成功或返回 `EINPROGRESS`，Redis 就会停止遍历后续候选地址并等待该套接字完成连接；此后发生的连接拒绝或超时均报告为 `IOERR error or timeout writing to target instance`。
- Go 标准库的 `net.Dialer` 会自动遍历地址并仅返回最终错误或超时，无法保留 `connecting to the client` 与 `writing to target instance` 之间的分界。

为对齐 Redis 7.2.4 的错误分类，pgredis 的 `MIGRATE` 连接器按解析顺序逐个尝试地址，并直接检查初次 `connect()` 系统调用的结果：

| 观察结果 | 连接器处理方式 |
| --- | --- |
| 地址解析失败、准备失败或在 `connect()` 前取消 | 返回连接阶段错误（`connecting to the client`） |
| 套接字创建失败，或初次 `connect()` 立即被拒绝 | 尝试下一个解析地址 |
| 初次 `connect()` 成功或返回 `EINPROGRESS` | 停止遍历地址，等待当前套接字 |
| 已进入连接流程的套接字随后失败、超时或被取消 | 返回写入阶段错误（`writing to target instance`），不再尝试其他地址 |
| `SO_ERROR` 为 `0` 且 `getpeername()` 成功 | 将已连接的套接字移交 `MIGRATE` 协议处理器 |

## 平台 libc 地址解析 {#resolution}

在启用 cgo 的 Linux 与 macOS 标准构建中，`MIGRATE` 调用平台 libc 的 `getaddrinfo()` 解析目标主机名，并使用仅设置 `AF_UNSPEC` 与 `SOCK_STREAM` 的清零 `addrinfo` 结构：

- 保留 libc 返回的地址顺序、地址族（`AF_INET` / `AF_INET6`）、协议、端口与 IPv6 数值 scope ID。
- 空主机名遵循本机 libc 行为（Linux `glibc` 返回 `EAI_NONAME`，而 macOS 解析为回环地址）。包含 `NUL` 字节或超过 `1,023` 字节的主机名会在调用 libc 前直接拒绝。
- 单个网关进程最多同时运行 `8` 个解析调用；地址解析与建立连接共享同一个截止时间。

## 确认顺序与提交边界 {#ownership}

1. `pg_redis` 扩展在源端 PostgreSQL 事务内检查权限、锁定源键并序列化 `DUMP` 载荷。
2. 连接器完成套接字移交后，网关向目标端发送 `AUTH`（若指定）与 `SELECT`，并在收到各自确认后才发送 `RESTORE`。
3. 只有目标端 `RESTORE` 返回精确 `+OK` 的键才会在源端删除（未指定 `COPY` 时）；源端 PostgreSQL 事务确认提交后，网关才向客户端返回完成。
4. 若目标确认丢失或源端提交结果未知，目标端可能已存在副本而源键仍在。网关绝不重放 `MIGRATE`，也不会通过删除目标键来补偿源端回滚。

## 当前限制 {#limits}

- **共享同一个 PostgreSQL 数据库的目标：** 由于 `MIGRATE` 事务在提交前持有源数据库的库级排他锁，若目标网关连接到同一个 PostgreSQL 数据库（即使选择不同的 Redis 逻辑库 `0`–`15`），目标端的 `AUTH`、`SELECT` 或 `RESTORE` 也会因等待同一把库级锁而超时。指向同一 PostgreSQL 实例内不同数据库的双网关迁移可正常工作（在提交 `715827aa0` 上已通过 8 种认证与协议组合共 96 个用例验证）。
- **SQL 事务与 `MULTI`/`EXEC`：** 在 `MULTI`/`EXEC` 内或通过 `redis.command` / `redis.command_bin` 调用 `MIGRATE` 时，若所有源键均不存在或已过期则返回 `NOKEY`；只要有源键存在就返回明确的范围错误，因为一旦远端写入生效，后续的本地 SQL 回滚将无法撤销远端修改。
