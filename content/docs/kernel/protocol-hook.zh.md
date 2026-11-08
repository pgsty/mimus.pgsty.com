---
title: "协议钩子"
description: "让扩展在独立端口上提供另一种线协议的 12 个文件的内核补丁。"
weight: 10
icon: fa-solid fa-plug
---

Mimus 协议钩子是打在 PostgreSQL 18.6 上的 12 个文件、+357/−18 行的内核补丁（[`pgsty/openhalo`](https://github.com/pgsty/openhalo) 提交 `c4b3cbe`）。新增的 357 行里有 181 行位于两个新建文件（`src/backend/postmaster/protocol_extension.c` 与 `src/include/postmaster/protocol_extension.h`）。补丁不含任何 MySQL 专属逻辑，只拦截后端进程与客户端通信的边界。

## 连接处理流程 {#flow}

1. 通过 `shared_preload_libraries` 加载的扩展在 `_PG_init()` 中调用 `RegisterProtocolExtension()`，拿到一个整数 `protocol_id`（范围 `1..MAX_PROTOCOL_EXTENSIONS`，其中 `MAX_PROTOCOL_EXTENSIONS` 为 `8`，`0` 代表原生 PostgreSQL 协议）。
2. 启动期间，`PostmasterMain()` 依次调用已注册扩展的 `listen_init` 回调。回调通过 `ListenServerPortForProtocol()` 绑定自己的 TCP 端口或 Unix 套接字，postmaster 把对应的 `protocol_id` 记录到 `ListenSocketProtocols[]`。
3. `ServerLoop()` 接受新连接时，把监听套接字的 `protocol_id` 写入 `ClientSocket.protocol_id`，然后派生普通的 PostgreSQL 后端进程。
4. `BackendInitialize()` 查询 `MyProtocolExtension = GetProtocolExtension(client_sock->protocol_id)`。若 `MyProtocolExtension` 为 `NULL`，后端原样执行 PostgreSQL 线协议；若非空，则把握手、认证、命令读取、顶层查询解析、结果集编码和错误上报交给扩展回调处理。

由于每条连接仍然是标准 PostgreSQL 后端进程，`max_connections`、`pg_stat_activity`、`pg_hba.conf`、TLS（`secure_open_server()`、`ssl_*`、`hostssl`、`pg_stat_ssl`）与查询取消全部直接复用。

## ProtocolExtensionConfig 回调 {#callbacks}

`ProtocolExtensionConfig` 结构体定义了 12 个回调，字段布局参照 Babelfish 的协议配置接口设计，便于协议实现同时适配两套接口。

| 回调 / 函数 | 位置 | 作用 |
| --- | --- | --- |
| `RegisterProtocolExtension()` / `listen_init` + `ListenServerPortForProtocol()` | `postmaster.c`、`protocol_extension.c` | 在 `shared_preload_libraries` 阶段注册协议、打开额外监听端口，并把 `ClientSocket.protocol_id` 传给子进程 |
| `start` | `backend_startup.c` | 替代 `ProcessSSLStartup()` 与 `ProcessStartupPacket()`；完成协议握手，填入 `port->user_name` 和 `port->database_name`，并设置 `MyBackendType = B_BACKEND` |
| `authenticate` | `postinit.c` | 在 `PerformAuthentication()` 内替代 `ClientAuthentication()`（此时已可读共享系统表） |
| `read_command` / `process_command` | `postgres.c` | 在 `PostgresMain()` 主循环中替代 `SocketBackend()`。返回 `PqMsg_Query` 时把以 NUL 结尾的查询串交给 `exec_simple_query()` 执行；其余协议报文由 `process_command` 处理 |
| `parse_query` | `postgres.c`（`pg_parse_client_query()`） | 只替换客户端顶层查询（`exec_simple_query()` 与 `exec_parse_message()`）的解析器；SQL 函数体和扩展脚本继续走原生 `pg_parse_query()` |
| `create_dest_receiver` / `end_command` / `null_command` / `send_ready_for_query` | `dest.c` | 编码结果集元组（`DestRemote`、`DestRemoteExecute`、`DestRemoteSimple`）、命令完成标签、空查询响应与就绪包 |
| `send_message` | `elog.c` | 替代 `send_message_to_frontend()`，按协议格式编码错误与提示（例如把 `SQLSTATE` 映射为 MySQL 错误码） |
| `report_param_status` / `comm_reset` | `guc.c`、`postgres.c` | 拦截 `GUC_REPORT` 参数状态广播，并在错误恢复期间重置协议状态 |
{.wide}

## 修改的文件 {#files}

| 文件 | 行数变化 | 改动内容 |
| --- | --- | --- |
| `src/include/postmaster/protocol_extension.h` | +123（新文件） | `ProtocolExtensionConfig`、`MyProtocolExtension` 与注册函数声明 |
| `src/backend/postmaster/protocol_extension.c` | +58（新文件） | 协议注册表（`MAX_PROTOCOL_EXTENSIONS = 8`） |
| `src/backend/postmaster/postmaster.c` | +52 | `ListenSocketProtocols[]`、`listen_init` 调用循环、`ListenServerPortForProtocol()` |
| `src/backend/tcop/backend_startup.c` | +38/−5 | 设置 `MyProtocolExtension` 并分派 `start` |
| `src/backend/tcop/postgres.c` | +32/−5 | `read_command`、`pg_parse_client_query()`、`process_command`、`comm_reset` |
| `src/backend/tcop/dest.c` | +27 | `create_dest_receiver`、`end_command`、`null_command`、`send_ready_for_query` |
| `src/backend/utils/misc/guc.c` | +13/−4 | `ReportGUCOption()` 中的 `report_param_status` |
| `src/backend/utils/error/elog.c` | +9 | `send_message_to_frontend()` 中的 `send_message` |
| `src/backend/utils/init/postinit.c` | +4/−1 | `PerformAuthentication()` 中的 `authenticate` |
| `src/include/libpq/libpq-be.h` | +1 | 在 `ClientSocket` 末尾追加 `int protocol_id` |
| `src/backend/postmaster/Makefile` | +1 | 编译 `protocol_extension.o` |
| `src/backend/postmaster/meson.build` | +1 | 编译 `protocol_extension.c` |
{.wide}

## 补丁深度与 ABI {#depth}

与其他多方言 PostgreSQL 分支对比（相对于官方 PostgreSQL 的 `src/` 非测试文件）：

| 内核 | 相对官方 PostgreSQL 的改动 | 内核改动范围 |
| --- | --- | --- |
| 协议钩子（`pg18-protocol-hooks`） | 12 个文件，+357/−18 | 只在客户端通信边界加钩子：监听、握手、认证、命令循环、客户端解析入口、结果与错误输出 |
| Babelfish 6.2（PG 18.6） | 277 个文件，+14,057/−734 | 协议钩子，外加 143 个面向 T-SQL 的分析器、规划器、执行器与系统表钩子 |
| IvorySQL 5.6（PG 18.6） | 2,782 个文件，+887,695/−5,188 | 内核树内包含 Oracle 解析器、PL/iSQL、内置类型以及系统表列改动 |
| openHalo 1.0（PG 14） | 约 320 个修改文件 + 约 11 万行新增 | 分叉 PG 14 分析器与执行器；改动 `DestReceiver` 签名、`pg_proc` 列和 `N_ACL_RIGHTS` |
{.wide}

协议钩子不碰分析器、规划器、执行器、系统表、解析树节点或存储层。原生 PostgreSQL 连接走的代码路径只多了一次 `MyProtocolExtension == NULL` 判断。唯一的结构体改动是在 `ClientSocket` 末尾追加 `int protocol_id`；该结构体只在 postmaster 与后端启动流程之间传递，扩展既不分配也不读取它。OpenHalo 18（`aux_mysql`）的认证、预编译语句、事务语义和 SQL 改写全部在扩展内完成，期间内核补丁一行未改。见 [ABI 兼容性](/docs/kernel/abi/)。

## 在其他分支与 PostgreSQL 19 上的验证 {#portability}

以下构建与测试全部于 2026-11-07 在 EL9 aarch64 环境、带 `--enable-debug --enable-cassert` 参数完成，结果仅对应所列构建。

| 目标内核 | 基线版本 | 补丁应用情况 | 内核回归 | 分支自带测试 | MySQL 测试套件 |
| --- | --- | --- | --- | --- | --- |
| 官方 PostgreSQL | 18.6 | 12 个文件，+357/−18 | 231/231 | — | 通过 |
| OrioleDB（`patches18_4`） | 18.6 | 同一补丁，0 冲突（3 个共同修改文件自动合并） | 231/231 | OrioleDB 1.10.2 `regresscheck`：11/52 失败，与无补丁基线完全一致 | 通过 |
| Percona Server for PostgreSQL 18.4.2 | 18.4 | 同一补丁，0 冲突（1 个共同修改文件自动合并） | 231/231 | `pg_tde` 2.2.2 TAP：7/41 失败，无补丁基线为 10/41（无新增失败） | 通过 |
| IvorySQL 5.6 | 18.6 | 同一补丁，2 处上下文冲突（`backend_startup.c`、`exec_parse_message`） | 231/231 | Oracle 回归：237/237 | `pg` 与 `oracle` 两种模式下均通过 |
| Babelfish 6.2 | 18.6 | 走 Babelfish 自带的 `ProtocolExtensionConfig` + 2 个文件 +36/−5 小补丁（`fn_parse_query`、`PROTOCOL_EXTENSION_FALLTHROUGH`） | 233/233 | 在合并研究底座上验证（见[统一底座研究](/docs/kernel/unified-base/)） | 通过 |
| PostgreSQL 19rc1 | 19rc1 | 11 个文件直接应用；`backend_startup.c` 有 1 处冲突（`ProcessStartupPacket()` 去掉了两个参数） | 239/239 | — | 扩展有 47 个编译错误（见 [PostgreSQL 19](/docs/kernel/pg19/)） |
{.wide}
