---
title: 把 MySQL 兼容做成 PostgreSQL 18 扩展
date: 2026-11-07
description: OpenHalo 18 如何用 12 个文件的通用协议钩子和 aux_mysql 扩展替代修改约 320 个内核文件的 PostgreSQL 14 分支、保持 PostgreSQL 18 ABI，以及对抗审查发现了哪些问题。
author: PGSTY
tags: [mysql, kernel, design]
---

openHalo 1.0 为了让 PostgreSQL 14 支持 MySQL 线协议与 SQL 方言，直接修改了约 320 个 PostgreSQL 内核文件。在将 MySQL 兼容能力迁移到 PostgreSQL 18.6 时，我们换了一条路线：在内核里只保留一个与具体协议无关的轻量钩子补丁，把 MySQL 线协议、语法解析、解析树改写与运行时语义全部收进可加载扩展 `aux_mysql`。

本文记录 2026-11-07 的移植研究，以及对 [OpenHalo 18](/docs/mysql/)（标签 `v18.6`，提交 `60e7a225`）的对抗审查结论。关于后续修复进展与当前状态，请查阅 [MySQL 状态](/docs/mysql/status/)。

## 为什么 openHalo 1.0 不能直接变基到 PostgreSQL 18 {#openhalo-1}

对 openHalo 1.0 源码树（标签 `v1.0-pg14`，提交 `f9aedb8`，基线最接近上游 `REL_14_13`，后合并至 `REL_14_18`）的盘点表明，跨越四个 PostgreSQL 大版本直接变基并不现实：

| 维度 | openHalo 1.0（`v1.0-pg14`） | 对移植与维护的影响 |
| --- | --- | --- |
| 内核改动规模 | 修改约 320 个文件（约 1.2 万行修改），并在 `src/` 下新增约 11 万行代码 | 分叉拷贝了 PG 14 的 analyzer 与 executor（`mys_gram.y` 约 2.4 万行，`mys_tablecmds.c` 约 1.7 万行），每个大版本升级都要重新分叉 |
| 扩展 ABI | 修改 `DestReceiver` 回调签名、`pg_proc` 增加一列、`N_ACL_RIGHTS = 14` | 与官方 PostgreSQL 14 二进制及预编译第三方扩展不兼容 |
| 内置类型分支 | 在 `bool`、`float`、`numeric`、`varlena`、`like` 等内置类型函数里硬编码 MySQL 协议分支 | 将外部方言语义混入 PostgreSQL 核心执行路径 |
| 原生解析器魔改 | 修改 PostgreSQL 原生解析器以接受反引号、`"..."` 字符串、`\'` 转义与 `DATE(text)` | `contrib/aux_mysql`（约 3.5 万行 SQL + `mysm` C 库）无法在未经修改的 PostgreSQL 原生解析器上完成安装 |
| 历史残留 | 由商业版 Halo 裁剪而来，残留未使用的 Oracle 兼容字段（`proaccess`）、回移的 `MERGE` 与 TDS 标签 | 与 PostgreSQL 15–18 原生特性叠加时增加额外的清理负担 |
{.wide}

从 PostgreSQL 14 到 18，上游合入了原生 `MERGE`，将 `Value` 节点替换为 `A_Const` 联合体，`returningList` 改为 `ReturningClause`，`GrantRoleStmt` 与 `PartitionStrategy` 结构调整，`varatt.h` 独立拆分，数十个 analyzer 与 executor 函数签名变化。若将散落在 320 个内核文件里的改动逐一变基，不仅每个大版本都要重来一遍，产出的内核依然无法直接加载 PGDG 扩展包。详见[从 openHalo 1.0 演进](/docs/mysql/architecture/#openhalo-1)。

## 12 个文件的协议钩子与 aux_mysql 扩展 {#hook-and-extension}

OpenHalo 18 将架构拆为两层：一层是对 MySQL 一无所知的通用内核补丁，另一层是承载全部 MySQL 逻辑的 `aux_mysql` 扩展（位于 `contrib/aux_mysql`，原型阶段工作名为 `halo_mysql`）。

```text
PostgreSQL 18.6 + protocol extension hooks (12 files, +357/-18)
  postmaster: listens on 5432 (libpq) and 3306 (MySQL) -> regular backends
  backend:    start (handshake) -> authenticate (HBA + verifier) -> read_command
              -> parse_query -> analyze / plan / execute -> DestReceiver -> end_command / send_message
       |
aux_mysql (contrib/aux_mysql)
  mysql_proto.c   MySQL wire packets, text and binary result sets, SQLSTATE -> MySQL errno
  mys_auth.c      caching_sha2_password (fast-auth shmem cache, TLS / RSA-OAEP full auth)
  mys_stmt.c      COM_STMT_PREPARE / EXECUTE / CLOSE / RESET / SEND_LONG_DATA
  mys_txn.c       autocommit, implicit commits, statement-level rollback via savepoints
  parser/         openHalo MySQL grammar (mys_gram.y + mys_scan.l, ~29.5k lines)
  mys_rewrite.c   raw parse-tree rewrite before pg_analyze_and_rewrite
  mys_utility.c   ProcessUtility_hook for MySQL DDL and ENGINE= / ENCRYPTION= mapping
  mysm/ + sql/    openHalo C runtime (~15.4k lines) and SQL catalog (~35k lines)
```

### 内核协议钩子 {#protocol-hook}

[协议钩子补丁](/docs/reference/patches/mysql/)（`pg18-protocol-hooks.patch`，PostgreSQL 18.6 上的提交 `c4b3cbe`）仅修改 12 个文件（`+357/−18` 行，含新增 `protocol_extension.c` 与 `protocol_extension.h` 的 181 行），只在后端进程与客户端通信的边界上挂载回调：

- **监听注册（`postmaster.c`、`protocol_extension.c`）**：扩展在 `_PG_init` 中通过 `RegisterProtocolExtension()` 与 `ListenServerPortForProtocol()` 绑定 3306 端口，并将 `ClientSocket.protocol_id` 传给子进程。
- **握手与认证（`backend_startup.c`、`postinit.c`）**：`start` 执行外部协议握手并设置 `MyBackendType = B_BACKEND`；`authenticate` 在共享系统表可读后替代 `ClientAuthentication()`。
- **命令循环与客户端解析入口（`postgres.c`）**：`read_command` 与 `process_command` 将文本查询（`COM_QUERY`）交回 `exec_simple_query()`，其余 `COM_*` 包由扩展处理。`pg_parse_client_query()` 中的 `parse_query` **仅对客户端顶层查询**替换解析器——SQL 函数体、`SPI` 与扩展脚本仍走原生 `pg_parse_query()`。
- **结果编码与错误上报（`dest.c`、`elog.c`、`guc.c`）**：`create_dest_receiver`、`end_command`、`null_command` 与 `send_ready_for_query` 编码 MySQL 结果集与 `OK`/`EOF` 包；`send_message` 将 `SQLSTATE` 映射为 MySQL 错误码；`report_param_status` 屏蔽 libpq 的 `ParameterStatus` 广播。

由于每条 MySQL 连接都是标准 PostgreSQL 后端进程，`max_connections`、`pg_stat_activity`、`pg_hba.conf`、查询取消以及复用 `secure_open_server()` 的 TLS（`ssl_*`、`hostssl`、`pg_stat_ssl`）直接生效。原生 libpq 连接仅多一次 `MyProtocolExtension == NULL` 判断。

### 把 MySQL 语义移出内核 {#moving-semantics}

为了不碰 PostgreSQL 的 analyzer、planner、executor 与系统表，`aux_mysql` 采用四项机制在扩展内实现兼容（详见[工作原理](/docs/mysql/architecture/)）：

1. **脚本化移植语法与 SQL 层**：`tools/port_grammar.py` 将 openHalo 约 2.95 万行的 `mys_gram.y` 与 `mys_scan.l` 转换为生成 PostgreSQL 18 解析节点；`tools/port_aux_sql.py` 将 3.5 万行的 `aux_mysql` SQL 定义（约 1,800 个函数、500 个运算符、180 张视图/表、70 种类型）改写为标准 PostgreSQL 语法。
2. **原始解析树改写（`mys_rewrite.c`）**：语法层不再修改核心解析节点结构，而是产出核外枚举标记（`AT_ModifyColumn`、`CONSTR_AUTOINC`、`ONCONFLICT_REPLACE`），在 `pg_analyze_and_rewrite()` 之前由 `mys_rewrite.c` 改写为标准身份列、`ON CONFLICT` 子句、`@user` / `@@system` 函数调用及默认 `COLLATE mysql.case_insensitive`。
3. **DDL 工具钩子（`mys_utility.c`）**：通过 `ProcessUtility_hook` 处理 `ALTER TABLE ... MODIFY / CHANGE / ADD INDEX / DROP PRIMARY KEY`、`SHOW` 命令、`USE <schema>` 以及 `ENGINE=` / `ENCRYPTION='Y'` 表访问方法映射。
4. **认证、预编译语句与事务（`mys_auth.c`、`mys_stmt.c`、`mys_txn.c`）**：约 3,400 行新写的 C 代码实现了 MySQL 8 默认的 `caching_sha2_password`（共享内存快速认证缓存 + TLS 或 RSA-OAEP 完整认证，直接校验 `pg_authid.rolpassword` 的 SCRAM/MD5 校验值）、`COM_STMT_*` 二进制预编译协议、`autocommit`、DDL 隐式提交与基于保存点的语句级回滚——实现期间 12 个文件的内核补丁一行未改。

## ABI 保持与跨内核移植验证 {#abi-and-portability}

将方言语义留在核外，直接保住了现有扩展的二进制兼容。2026-11-07（EL9 aarch64，`--enable-debug --enable-cassert` 构建），我们用 `abidiff` 对比了协议钩子与其他多方言分支：

| 内核方案 | 相对官方 PG 的 `src/` 非测试文件改动 | `abidiff` 结构体 / 函数签名变化 | `NodeTag` 守卫 | 现成 PG 18 扩展包实测 |
| --- | --- | --- | --- | --- |
| 协议钩子（`pg18-protocol-hooks`） | 12 文件，`+357/−18` | 1 处内部结构体（`ClientSocket` +8B），0 签名变化 | 不变（`479`） | 所测 11 个 C 与 Rust 扩展包全部通过 |
| Babelfish 6.2（PG 18.6） | 277 文件，`+14,057/−734` | 31 处结构体（含 `FuncExpr`、`SelectStmt`、`Port`），5 处签名 | 改变（`479` → `480`） | Citus 崩溃；`pg_search` 报错 |
| IvorySQL 5.6（PG 18.6） | 2,782 文件，`+887,695/−5,188` | 49 处结构体 + `pg_attribute`、`pg_class`、`pg_proc` 系统表列 | 改变 | 不重编无法兼容 |
| openHalo 1.0（PG 14） | 约 320 个文件修改 + 约 11 万行新增 | 修改 `DestReceiver`、`pg_proc`、`N_ACL_RIGHTS` | — | 与官方 PG 14 扩展二进制不兼容 |
{.wide}

协议钩子不改任何解析节点、系统表或导出函数签名，仅在 `src/include/libpq/libpq-be.h` 的 `ClientSocket` 末尾追加 `int protocol_id`（`sizeof(ClientSocket)` 由 144 变为 152 字节），该结构体只在 `postmaster.c`、`launch_backend.c` 与 `backend_startup.c` 间传递。PGDG 与 Pigsty 现成的 PostgreSQL 18 扩展包——PostGIS 3.6、`pgvector` 0.8、Citus 14.3、TimescaleDB 2.31、`pg_cron`、`orafce`、VectorChord、`vchord_bm25`、`pg_search`、`pg_graphql` 与 `pgs3`——原样加载并通过冒烟测试（见 [ABI 兼容性](/docs/guides/extensions/#abi)与[扩展兼容矩阵](/docs/guides/extensions/)）。

2026-11-07 同一天，这套钩子与扩展还在另外五棵源码树上完成了验证（EL9 aarch64，`--enable-debug --enable-cassert`；见[在其他内核上运行](/docs/mysql/architecture/#matrix)与 [PostgreSQL 19](/docs/reference/patches/base/)）：

- **OrioleDB（基于 PG 18.6 的 `patches18_4`）与 Percona Server for PostgreSQL 18.4.2**：补丁 **0 冲突**打上。在将 `ENGINE=OrioleDB` 映射为 `orioledb`、`ENCRYPTION='Y'` 映射为 `pg_tde` 的 `tde_heap` 时，发现并修复了一处跨扩展安全隐患：`pg_tde` 在 `ddl_command_start` 事件触发器里决定新文件是否加密，而 `aux_mysql` 原先用 `PROCESS_UTILITY_SUBCOMMAND` 执行拆解后的 `ALTER TABLE` 子命令，绕过了事件触发器，导致 `ALTER TABLE ... ENCRYPTION='Y'` 写出明文数据文件。改为 `PROCESS_UTILITY_QUERY` 后经磁盘扫描确认无明文。
- **IvorySQL 5.6（PG 18.6）**：仅 **2 处上下文冲突**。处理掉重复 `sys` schema、保留既有 `varchar → bigint` cast 并合并 `shared_preload_libraries` 后，单实例可同时服务 1521（Oracle）、3317（MySQL）与 5443（PostgreSQL）三个端口。
- **Babelfish 6.2（PG 18.6）**：适配 Babelfish 自带的 `ProtocolExtensionConfig`，仅需 2 个文件（`+36/−5` 行）补丁追加 `fn_parse_query` 与 `PROTOCOL_EXTENSION_FALLTHROUGH`。
- **PostgreSQL `19rc1`**：仅 `backend_startup.c` 因 `ProcessStartupPacket()` 删掉两个布尔参数产生 **1 处冲突**；`19rc1` 内核回归 **239/239** 全部通过，`aux_mysql` 扩展自身有 47 处 PG 19 内部 API 编译错误待适配。

## 对抗审查在 v18.6 中发现的问题 {#review}

2026-11-07，对抗审查在 EL9.8 aarch64（`--enable-debug --enable-cassert --with-openssl --with-icu`）下，将 OpenHalo 18 `v18.6`（`60e7a225`，OpenHalo 层 `c380da3`）与官方 PostgreSQL 18.6 及 openHalo 1.0（`v1.0-pg14` / `f9aedb8`）做了同场景实测对比。

审查确认内核补丁通过了 PostgreSQL 核心 `make check`（231/231）、`isolation`（122/122）与 `check-world` SQL 子集（688/688），常用客户端（Connector/J 8.4.0、`go-sql-driver` v1.9.3、PyMySQL v1.1.1、`mysql` CLI、`sysbench` 1.0.20）均能默认直连；但审查**否决了将 `v18.6` 作为稳定发版基线**，列出 **11 项 A 类发版阻断缺陷**与 **3 项验收/表述门禁**：

| 编号 | OpenHalo 18 `v18.6`（`60e7a225`）中的问题 | 相对 openHalo 1.0（`f9aedb8`）的归因 |
| --- | --- | --- |
| `F01` | 分区父表执行 `ALTER TABLE ... AUTO_INCREMENT` 触发 `table_is_empty` 后端 `SIGSEGV`，中断全实例会话 | **18 新增崩溃回归**（1.0 不崩溃，但起点设置无效） |
| `F02` | `AUTO_INCREMENT` 高水位倒退：`is_called=false` 时显式插小值或仅持 `UPDATE` 权限调 `mysql.setval()` 会压低序列 | **18 回归**（1.0 生成 `100` 且保持 `last_value = 100`） |
| `F03` | 并发事务先 `nextval` 再显式插入 ID 时，`sequence_advance` 升级 `ExclusiveLock` 触发死锁（`1213`） | **18 回归**（1.0 双事务均提交） |
| `F04a` | 默认 `aux_mysql` 后台初始化 worker 与 `pg_dump` 恢复并发竞争，并干扰 `pg_visibility` TAP 测试 | **18 新增集成问题**（1.0 手工建扩展） |
| `F05` | `CREATE TABLE ... LIKE` 漏挂 `AUTO_INCREMENT` 同步触发器，显式插值后默认插入产生重复键 | **18 回归** |
| `F06a` | `SHOW CREATE TABLE` 输出字面量 `\n` 且漏掉 `AUTO_INCREMENT`（`SHOW COLUMNS` 漏掉 `Extra`） | **18 回归** |
| `F07` | `UNSIGNED AUTO_INCREMENT` 去掉无符号域时未补非负 `CHECK` 约束，静默接受 `-1` | **18 回归**（1.0 拒绝 `-1`） |
| `F09a` | `ALTER TABLE ... ADD COLUMN` 未写 `COLLATE` 时硬编码 `table_ci = true`，改变二进制表比较语义 | **18 回归** |
| `F11` | `BLOB` / `VARBINARY` 二进制参数（`0x00`、`0x80`、`0xff`）被 UTF-8 路径拒绝 | **18 回归** |
| `F13` | `COM_STMT_EXECUTE` 对 `DATETIME(3)` 与 `DATETIME(6)` 返回 `decimals = 0`，静默丢小数秒 | **18 新协议缺陷**（1.0 在 `Prepare` 阶段即报错） |
| `N01` | `COM_RESET_CONNECTION` 返回成功但未回滚未提交事务，也未清空 `@user` 变量 | **18 回归**（回滚与清变量退化） |
| `G01`–`G03` | `tests/run.sh` 漏判 `m1`–`m4` 与 `sysbench` 错误；文档夸大“零 ABI 变化”（`ClientSocket` 144 → 152B）；完整 `check-world` 超时（`RC=124`） | **18 验收与文档门禁** |
{.wide}

对照实验同时区分了 B 类问题的来源：单条 `ALTER` 自增起点失效（`F08`）、`ENUM`/`SET` 缺失（`F10`）、`CHAR(n)` 尾部空格（`F12`）、负 `TIME` 报错（`N02`）、`FLOAT` 协议类型码变为 `5`（`N03`）与 `SHOW WARNINGS` 缺失（`N04`）属于 18 回归；Meson 缺扩展（`F14`）与 `mysql.max_allowed_packet` 占位失效（`F16a`）属于 18 新构建/配置问题；`NO_BACKSLASH_ESCAPES` 缺 `512` 状态位（`F15`）、`SHOW CREATE` 漏 `ON UPDATE`（`F06b`）与 `1.0.14.18` 版本串阻断 `pg_upgrade`（`N05`）则是 1.0 遗留问题。

在 `v18.6` 的外部套件中，`go-sql-driver` v1.9.3 服务端测试 49/72 通过（21 失败、2 跳过），PyMySQL v1.1.1 为 123/175 通过（39 失败、12 跳过、1 xfail），`sysbench` 1.0.20 读写与只写场景分别忽略了 42 个和 264 个错误。审查粗估处理 A 类阻断项与门禁约需 20–35 人日（粗略估计，非排期承诺）。

## 阶段性结论 {#takeaways}

2026-11-07 的移植与审查给出了两条明确结论：

1. **“薄协议钩子 + 扩展”的架构边界成立。** 实现 MySQL 兼容无需维护 320 个文件的内核分叉；12 个文件的通用协议钩子足以让扩展承载 MySQL 线协议、解析器与运行时语义，同时保住 PostgreSQL 18 的扩展 ABI。
2. **OpenHalo 18 `v18.6` 属于开发预览。** 用解析树改写、触发器与新写的线协议代码替代分叉内核后，在自增序列单调性、DDL 往返、二进制参数与连接重置上引入了真实回归。

后续本地提交已着手修复 A 类阻断项与部分 B 类缺口。各项问题的最新状态见 [MySQL 状态](/docs/mysql/status/)与 [MySQL 兼容性](/docs/mysql/compatibility/)。
