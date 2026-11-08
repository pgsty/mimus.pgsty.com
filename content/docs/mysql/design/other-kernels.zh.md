---
title: "在其他内核上"
description: "在 IvorySQL、OrioleDB、Percona、Babelfish 内核上运行 aux_mysql，以及把 ENGINE= 映射到访问方法。"
weight: 20
icon: fa-solid fa-shuffle
---

由于 12 个文件的[协议钩子](/docs/kernel/protocol-hook/)只触及后端进程与客户端对话的边界（`postmaster.c`、`backend_startup.c`、`postinit.c`、`postgres.c`、`dest.c`、`elog.c`、`guc.c`），2026-11-07 的研究构建在 Enterprise Linux 9 aarch64（`--enable-debug --enable-cassert`）上将该补丁与 `aux_mysql` 扩展移植到了另外四个 PostgreSQL 18 分支内核中进行验证。

> [!NOTE]
> 以下跨内核验证均基于 2026-11-07 的研究构建（`v18.6` 基线）。审查后的本地提交 `9dc937f`（未推送）为修复 `F02`/`F03` 在 `src/backend/commands/sequence.c` 中新增了 `SetSequenceValueAtLeast` 接口，因此在其他内核分支上运行更新后的 `aux_mysql` 需同步移植该序列接口并重新验证。OrioleDB 与 Babelfish 均不在 Mimus 1 的首发范围内，见[路线图](/docs/intro/roadmap/)。

## 在四个 PostgreSQL 18 内核分支上的验证 {#matrix}

| 内核分支 | 基线版本 | 该分支相对官方 `src/` 的非测试改动 | 运行 MySQL 所需的内核改动 | PG 核心回归 | 分支自带测试 | 自带 MySQL 套件 |
| --- | --- | --- | --- | --- | --- | --- |
| 官方 PostgreSQL | 18.6 | — | 12 文件协议钩子（`+357/−18`） | 231 / 231 | — | 通过 |
| IvorySQL 5.6 | 18.6 | 1,604 个文件 | 同一 12 文件补丁（2 处上下文冲突） | 231 / 231 | Oracle 回归 237 / 237 | `pg` 与 `oracle` 模式下均通过 |
| OrioleDB `patches18_4` | 18.6 | 210 个文件（`+6,117/−1,505`） | 同一 12 文件补丁（0 冲突） | 231 / 231 | `orioledb` 1.10.2 `regresscheck`：11 / 52 失败（与不打补丁基线完全一致） | 通过 |
| Percona Server for PG 18.4.2 | 18.4 | 36 个文件（`+12,670/−253`） | 同一 12 文件补丁（0 冲突） | 231 / 231 | `pg_tde` 2.2.2 TAP：7 / 41 失败，基线 10 / 41（无新增失败；需外部 Vault/KMIP） | 通过 |
| Babelfish 6.2 | 18.6 | 269 个文件（`+14,057/−734`） | 复用 Babelfish 自带协议 API + 2 文件增量补丁（`+36/−5`） | 233 / 233 | 双协议同实例共存见[统一底座研究](/docs/kernel/unified-base/) | 通过 |

OrioleDB 与 Percona（`pg_tde`）改动的是存储层（TableAM、检查点、undo 日志、SMGR 与 WAL 加密），因此 12 文件的协议钩子在这两个内核上打补丁时均为 0 文本冲突：与 OrioleDB 仅有 3 个文件存在文件级交集（`postmaster.c`、`elog.c`、`postinit.c`），与 Percona 仅有 1 个文件交集（`postmaster.c`），且各自挂载的是互不干扰的独立钩子。

## IvorySQL：同一实例运行三种方言 {#ivorysql}

将 12 文件协议钩子打到 IvorySQL 5.6 上之后，同一个数据库实例可以同时对外提供三种协议与方言，并读写同一批表：

- **1521 端口（Oracle 兼容）**：支持 `SYSDATE`、`DUAL`、`NVL`、PL/iSQL 与 `VARCHAR2`。
- **3317 端口（MySQL 协议）**：运行 `aux_mysql` 的 DDL 与 DML；从 MySQL 端口创建的表可直接从 Oracle 端口读取。
- **5443 端口（原生 PostgreSQL）**：标准 libpq 连接。

叠加运行过程中暴露出三处扩展层面的运行时冲突，均已在 `aux_mysql` 侧解决：

1. **同名 `sys` schema 冲突**：IvorySQL（以及 Babelfish）自带 `sys` schema，而 openHalo 的 `aux_mysql` 也会创建一个未实际使用的 `sys` schema（MySQL 解析器已将对 `sys` 库的访问映射至 `mys_sys`），导致 `CREATE EXTENSION` 报错失败。`port_aux_sql.py` 已去掉对 `sys` schema 的创建。
2. **库级类型转换（cast）冲突**：PostgreSQL 的 `CREATE CAST` 不属于任何 schema。`aux_mysql` 注册 47 个内置类型转换，IvorySQL 的 Oracle 模式注册 268 个，两者在 `varchar → bigint` 上发生冲突。`port_aux_sql.py` 已改为“若已存在则跳过”。由于 `aux_mysql` 的 47 个转换中有 5 个是隐式转换（implicit cast），会对同一 PostgreSQL 数据库内的所有会话生效，建议为 MySQL 分配独立的数据库。
3. **`shared_preload_libraries` 覆盖**：IvorySQL 在 `ivorysql.conf` 中设置了 `shared_preload_libraries = 'gb18030_2022, liboracle_parser, ivorysql_ora'`。若在配置文件末尾另起一行写 `shared_preload_libraries = 'aux_mysql'`，会静默覆盖 Oracle 预加载库导致 1521 端口报错；多扩展预加载必须合并为一个逗号分隔的列表。

## Babelfish：复用 Babelfish 自带的协议接口 {#babelfish}

Babelfish 6.2 在 `libpq-be.h` 中自带了一套 `ProtocolExtensionConfig` 协议扩展机制（`listen_init_hook` 与 `listen_add_socket()`），接口形态与 12 文件协议钩子基本同构。`aux_mysql` 在编译期检测 Babelfish 头文件并生成约 300 行的适配层（`HALO_BABELFISH_API`），无需打 12 文件补丁，只需在 Babelfish 内核侧补充 2 个文件（`+36/−5` 行）的最小增量：

1. **客户端解析入口（`fn_parse_query`）**：Babelfish 的 `raw_parser_hook` 仅在 `sql_dialect == TSQL` 时生效，而该全局开关在 Babelfish 内核中被检查了 160 处，MySQL 会话不能借用。增量补丁在 `ProtocolExtensionConfig` 结构体末尾追加 `fn_parse_query`（不改变 `babelfishpg_tds` 的按位置初始化），由 `pg_parse_client_query()` 在顶层查询入口调用。
2. **命令回退执行（`PROTOCOL_EXTENSION_FALLTHROUGH`）**：在 Babelfish 中，一旦设置了 `fn_process_command()` 就会接管所有命令，而 `postgres.c` 中的 `exec_simple_query()` 是 `static` 函数。增量补丁允许 `fn_process_command()` 返回 `PROTOCOL_EXTENSION_FALLTHROUGH`，将 `COM_QUERY` 交回 PostgreSQL 原生查询主循环。

与 12 文件协议钩子不同，Babelfish 的 `ListenServerPort()` 会将它打开的每个套接字都登记为 libpq 协议，因此 `aux_mysql` 的 Babelfish 适配层需自行创建监听套接字（与 `babelfishpg_tds` 做法相同），在 `fn_start` 中显式设置 `MyBackendType = B_BACKEND`，并在 `fn_authenticate` 内自行处理认证超时与连接日志。

在随后的[统一底座研究](/docs/kernel/unified-base/)中，`babelfishpg_tds`（1433 端口 TDS）与 `aux_mysql`（3306 端口 MySQL）已在同一实例的不同 PostgreSQL 数据库上验证了并存运行。

## 将 `ENGINE=` 与 `ENCRYPTION=` 映射到表访问方法 {#storage-options}

当 `aux_mysql` 运行在提供扩展表访问方法的内核（如 OrioleDB 的 `orioledb` 或 Percona `pg_tde` 的 `tde_heap`）上时，它会接通 openHalo 1.0 原先直接丢弃的 MySQL 表级存储选项：

| MySQL 表选项 | `aux_mysql` 中的 PostgreSQL 映射 |
| --- | --- |
| `ENGINE=InnoDB` / `ENGINE=MyISAM` | 保持默认的 `heap` 表访问方法。 |
| `ENGINE=<name>`（如 `ENGINE=OrioleDB`） | 在 `CREATE TABLE` 时将表访问方法设为 `<name>`（`orioledb`），或在 `ALTER TABLE` 时执行 `ALTER TABLE ... SET ACCESS METHOD <name>`。 |
| `ENCRYPTION='Y'` | 已安装 `pg_tde` 时选用 `tde_heap` 访问方法；未安装 `pg_tde` 时直接报错，绝不将要求加密的表静默存为明文。 |
{.fields}

### 为什么拆解出的 DDL 子命令必须触发事件触发器 {#event-triggers}

将 `aux_mysql` 与 `pg_tde` 组合验证时，发现了一个对多扩展共用内核具有普遍意义的安全隐患：

`pg_tde` 依靠 `ddl_command_start` 事件触发器来决定新生成的表底层文件是否加密。`aux_mysql` 最初使用 `PROCESS_UTILITY_SUBCOMMAND` 执行从 MySQL `ALTER TABLE` 拆解出的 PostgreSQL `ALTER TABLE` 子命令，而 `PROCESS_UTILITY_SUBCOMMAND` 不会触发事件触发器。结果执行 `ALTER TABLE t ENCRYPTION='Y'`（以及对已加密表执行 `ALTER TABLE t MODIFY ...`）后，系统表 `pg_class` 中记录的访问方法虽然变成了 `tde_heap`，落盘的数据文件却仍是**明文**。

将 `mys_utility.c` 的分发方式改为 `PROCESS_UTILITY_QUERY` 后，所有改写出的 DDL 子命令都会正常触发 `ddl_command_start` 事件触发器，并由 `tests/engines_check.sh` 扫描底层数据文件确认磁盘上无明文残留。
