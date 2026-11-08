---
title: "状态"
description: "OpenHalo 18 对抗审查的结果、阻断发布的问题及其修复进度。"
weight: 60
icon: fa-solid fa-flask-vial
---

OpenHalo 18 当前处于**开发预览**阶段。已公开在 [pgsty/openhalo](https://github.com/pgsty/openhalo) 的源码位于 tag `v18.6`（提交 `60e7a225`，OpenHalo 层提交 `c380da3`）。2026-11-07 的对抗审查判定 `v18.6` 不能作为稳定发布基线；针对阻断问题的修复已提交在本地分支（`9dc937f..407f15f`），尚未推送至 GitHub。

## 审查结论 {#summary}

2026-11-07 的对抗审查在 Enterprise Linux 9.8 aarch64 平台上，使用 `--enable-debug --enable-cassert --with-openssl --with-icu` 构建参数，将 `v18.6`（`60e7a225`）与官方 PostgreSQL 18.6 及 openHalo 1.0（`v1.0-pg14` / `f9aedb8`）进行了独立对照。

审查证实“12 个文件的协议钩子加扩展”路线通过了 PostgreSQL 基础回归、隔离测试及 5 个 PGDG 扩展的代表性冒烟测试；但 `aux_mysql` 新移植代码仍存在导致整个实例会话中断的崩溃、自增高水位倒退、序列锁升级死锁、后台建扩展与恢复竞争，以及二进制与时间精度的协议回归。

| 测试项 | 官方 PG 18.6 | OpenHalo `v18.6`（`60e7a225`） | `v18.6` 审查结论 | 本地修复（`9dc937f`，未推送） |
| --- | --- | --- | --- | --- |
| `make check` | 231 / 231 | 231 / 231 | 通过（预加载 `aux_mysql`，设 `mysql.port=0`） | 231 / 231 |
| isolation `check` | 122 / 122 | 122 / 122 | 通过 | 122 / 122 |
| `check-world`（SQL 子集） | 688 / 688 | 688 / 688 | SQL 子集通过，不代表完整 `check-world` 通过 | 688 / 688 |
| `check-world`（整条命令） | `RC=2`（2 项环境 locale 缺失） | `RC=124`（2,400 秒超时，22 个 TAP 文件失败或未完成） | 受默认后台进程及标签 provider 副作用阻断 | `RC=0`（25,830 条 TAP 断言，231 完成、24 跳过） |
| `installcheck-world`（SQL 原始结果） | 572 / 575 | 572 / 575 | 3 项连接环境错误在修正环境后重跑通过 | 576 / 576 |
| `installcheck-world`（整套） | 仅环境项失败 | 默认自动建扩展后台进程引入额外失败（`pg_dump`、`pg_visibility`） | 受阻断（`F04a`） | `RC=0`（18,680 条 TAP 断言，201 完成、13 跳过） |
| PGDG 扩展冒烟 | 5 / 5 | 5 / 5 | PostGIS、pgvector、Citus、TimescaleDB、`pg_cron` 代表性操作通过 | 未在 `9dc937f` 上重跑 |
| 自带 MySQL 套件（`run.sh`） | 不适用 | 16 / 16 个有失败判定的组通过；4 个 `m1`–`m4` 脚本只打印错误 | 脚本漏判 `m1`–`m4` 错误（`G01`） | 22 / 22 组通过，0 跳过 |
| 外部 Go `go-sql-driver` v1.9.3 | 不适用 | 服务端用例 49 / 72 通过（21 失败、2 跳过；总计 140 / 163） | 部分兼容 | 服务端用例 51 / 72 通过（19 失败、2 跳过；总计 142 / 163） |
| 外部 Python `PyMySQL` v1.1.1 | 不适用 | 123 / 175 通过（39 失败、12 跳过、1 xfail） | 部分兼容 | 132 / 175 通过（30 失败、12 跳过、1 xfail） |
| `sysbench` 1.0.20 | 不适用 | 4 / 4 场景完成；2 / 4 零错误 | 读写与纯写场景分别忽略 42、264 个错误 | 4 / 4 完成；读写与纯写分别忽略 38、308 个错误（`RC=1`） |

## A 类阻断发布问题 {#blockers}

审查将 11 项产品缺陷（`F01`–`F07`、`F09a`、`F11`、`F13`、`N01`）与 3 项验收/口径要求（`G01`–`G03`）定为稳定发版前必须处理的 A 类阻断项。

| 编号 | 级别 | `v18.6`（`60e7a225`）中的问题 | 相对 1.0（`pg14`）来源 | 当前状态 |
| --- | --- | --- | --- | --- |
| `F01` | P1 | 对分区父表执行 `ALTER TABLE ... AUTO_INCREMENT` 触发后端 `SIGSEGV`（`table_is_empty` 对无表访问方法的父表调用 `table_beginscan`），postmaster 终止全部连接并重启恢复 | 18 新增崩溃（1.0 不崩溃，但修改起点不生效） | 已在本地提交 `9dc937f` 修复（未推送）：扫描前拒绝分区父表；完整分区自增仍不支持 |
| `F02` | P1 | 自增高水位在序列尚未调用 `nextval`（空表设 `AUTO_INCREMENT=100` 后显式插入 `5`，下一值退回 `6`）或调用方仅有序列 `UPDATE` 权限、无 `SELECT` 权限时发生倒退 | 18 回归（1.0 生成 `100` 且保持 `last_value=100`） | 已在本地提交 `9dc937f` 修复（未推送）：新增原子接口 `SetSequenceValueAtLeast` |
| `F03` | P1 | 两个并发事务各自先执行默认自增插入（持有序列关系锁），再执行显式 ID 插入时，`sequence_advance` 申请 `ExclusiveLock` 产生可复现的锁升级死锁（`1213`） | 18 回归（1.0 两事务均提交） | 已在本地提交 `9dc937f` 修复（未推送）：在序列页锁下原子推进，移除关系锁升级 |
| `F04a` | P1 | 默认开启的 `aux_mysql setup` 后台进程与 `pg_dump` 全量恢复竞争，报 `pg_extension_name_index` 重复键，并干扰 `pg_visibility` TAP 测试 | 18 新增集成问题（1.0 为手工建扩展） | 已在本地提交 `9dc937f` 修复（未推送）：移除后台进程，改为首个超级用户 MySQL 连接同步安装并串行化 |
| `F05` | P1 | `CREATE TABLE ... LIKE` 复制了 PostgreSQL 标识列，但未挂载自增同步触发器，显式插入 ID 后再执行默认插入会撞重复键 | 18 回归 | 已在本地提交 `9dc937f` 修复（未推送） |
| `F06a` | P1 | `SHOW CREATE TABLE` 输出字面 `\n` 字符而非换行，且丢失 `AUTO_INCREMENT` 属性（`SHOW COLUMNS` 的 `Extra` 也为空），导出 DDL 无法回放 | 18 回归 | 已在本地提交 `9dc937f` 修复（未推送） |
| `F07` | P1 | `UNSIGNED AUTO_INCREMENT` 列为满足 PostgreSQL 标识列类型要求被降为基础整数，却未补回非负约束，允许插入 `-1` | 18 回归（1.0 拒绝 `-1`） | 已在本地提交 `9dc937f` 修复（未推送） |
| `F09a` | P1 | `ALTER TABLE ... ADD COLUMN` 未显式写 `COLLATE` 时硬编码 `table_ci=true`，在 `COLLATE=utf8mb4_bin` 的二进制表上把新增字符串列改成大小写不敏感 | 18 回归 | 已在本地提交 `9dc937f` 修复（未推送）：通过对象安全标签持久化表级默认排序规则 |
| `F11` | P1 | 普通驱动向 `BLOB` / `VARBINARY` 列传含 `0x00`、`0x80`、`0xff` 的二进制参数时走 UTF8 文本路径，被报非法字节序列拒绝 | 18 回归 | 已在本地提交 `9dc937f` 与 `a5d56cf` 修复（未推送） |
| `F13` | P1 | 二进制协议 `COM_STMT_EXECUTE` 对 `DATETIME(3)` / `DATETIME(6)` 返回 `decimals = 0` 元数据，导致预编译查询丢失小数秒 | 18 新协议缺陷（1.0 在 `Prepare` 阶段即报错） | 已在本地提交 `9dc937f` 修复（未推送） |
| `N01` | P1 | `COM_RESET_CONNECTION` 返回成功并关闭预编译句柄，但未回滚未提交事务，也未清空 `@user` 会话变量 | 18 回归（事务与用户变量清理退化） | 已在本地提交 `9dc937f` 修复（未推送）：重置时回滚事务、清理会话状态与用户变量 |
| `G01` | P2 | `tests/run.sh` 对 `m1`–`m4` 只统计不判败、缺少 Go/Java 工具链时静默跳过、覆盖同名日志，并把带被忽略错误的 `sysbench` 算成通过 | 18 验收脚本问题 | 已在本地提交 `9dc937f` 修复（未推送） |
| `G02` | P2 | 文档声称“零 ABI 变化”与“全部测试通过”，而实际安装头中 `sizeof(ClientSocket)` 从 144 变为 152 字节（`libpq-be.h` 增加 `int protocol_id`） | 18 表述失准 | 已在 Mimus 文档及本地提交 `9dc937f` 中修正（未推送） |
| `G03` | 验收门 | 隔离并消除 OpenHalo 独有的 `check-world` / `installcheck-world` 失败，在默认配置下完成全套回归 | 18 验收门 | 已在本地 `9dc937f` build-7 上完成验证（未推送） |

## B 类与 C 类问题 {#other-findings}

B 类为影响兼容性或运维、建议修复或明确限制边界的问题；C 类为低频差异、编译告警与多平台验证缺口。

| 编号 | 分类 / 级别 | `v18.6`（`60e7a225`）中的问题 | 当前状态 |
| --- | --- | --- | --- |
| `F08` | B · P2 | 单条 `ALTER TABLE ... MODIFY col BIGINT AUTO_INCREMENT, AUTO_INCREMENT=100` 忽略起点 `100`（未先刷出新增 identity 子命令） | 已在本地提交 `9dc937f` 修复（未推送） |
| `F10` | B · P2 | 含 `ENUM(...)` 或 `SET(...)` 的 `CREATE TABLE` 报类型不存在；1.0 支持建表与插入 | 原生类型未修；本地提交 `9dc937f`（未推送）提供迁移检查器与 `TEXT` + `CHECK` 转换示例 |
| `F12` | B · P2 | 读取 `CHAR(n)` 返回尾部填充空格（`CHAR(5)` 返回 `'a    '`），未按 MySQL 默认规则去尾空格 | 已在本地提交 `9dc937f` 修复（未推送） |
| `F14` | B · P1（Meson） | Meson 构建能完成安装并写入默认预加载 `aux_mysql` 的配置样例，但未编译安装 `aux_mysql`，导致 `initdb` 失败 | 本地提交 `9dc937f`（未推送）改为在 Meson 配置阶段直接报错拒绝，指引使用 GNU `make` |
| `F15` | B · P2 | 执行 `SET sql_mode = 'NO_BACKSLASH_ESCAPES'` 后，OK/EOF 包未置位 512 状态标志，客户端仍按反斜杠转义（1.0 遗留） | 已在本地提交 `9dc937f` 修复（未推送） |
| `F04b` | B · P2 | 实例启动后扩展尚未建好时的早到 MySQL 连接报 `schema "mysql" does not exist`；目标库不存在时后台进程退出且不重试 | 已在本地提交 `9dc937f` 修复（未推送）：由首个超级用户连接同步完成安装 |
| `F06b` | B · P2 | `SHOW CREATE TABLE` 与 `SHOW COLUMNS` 漏掉 `ON UPDATE CURRENT_TIMESTAMP` 定义（1.0 遗留） | 已在本地提交 `9dc937f` 修复（未推送） |
| `N02` | B · P2 | 负 `TIME` 字面量（`'-01:02:03'`）及超过 24 小时的时长报语法错误；1.0 可返回负时长 | 原生 `TIME` 未修；本地提交 `9dc937f`（未推送）提供转为 `INTERVAL` 的迁移说明 |
| `N03` | B · P2 | `FLOAT` 列在协议元数据中返回 `DOUBLE`（类型码 `5`）而非 `FLOAT`（类型码 `4`） | 已在本地提交 `9dc937f` 修复新表行为（未推送）：`FLOAT` 映射 `float4`（码 `4`），`DOUBLE` 与 `FLOAT(25..53)` 映射 `float8`（码 `5`） |
| `N04` | B · P2 | `SHOW WARNINGS` 与 `SHOW ERRORS` 报语法错误 | 本地提交 `9dc937f`（未推送）已部分实现（缓存最多 64 条错误/警告）；PostgreSQL `NOTICE` 转 MySQL Note 1051 仍未修 |
| `N05` | B · P1（升级） | 从 openHalo 1.0（版本串 `1.0.14.18`）运行 `pg_upgrade` 被识别为 1.0 并查找 `pg_resetxlog` 而失败 | 本地提交 `9dc937f`（未推送）已改为明确拒绝，不支持 1.0 → 18 物理升级 |
| `F16a` | B · P2 | `v18.6` 未注册 `mysql.max_allowed_packet` 参数（仅作无效占位，`@@max_allowed_packet` 恒为 `536870912`）；残留 `database_compat_mode` 导致启动 `FATAL` | 本地提交 `9dc937f`（未推送）已恢复 `mysql.max_allowed_packet`（默认 64 MiB）并提供配置预检脚本 |
| `F09b` | C · P3 | PostgreSQL 数组列（`varchar(10)[]`）上的显式 `COLLATE utf8mb4_general_ci` 被 `is_string_column` 删去 | 未修 |
| `F16b` | C · P3 | `README.md` 缺少 `sudo` / `mariadb` 依赖说明和修改 `listen_addresses` 后的 `restart` 步骤；`CONTRIBUTING.md` 仍残留 `database_compat_mode` | 已在 Mimus 文档及本地提交 `9dc937f` 中修正（未推送） |
| `N06` | C · P3 | 完整构建存在 8 条编译警告（7 条沿自 1.0，1 条为 18 移植新增未使用辅助函数） | 未修 |
| `N07` | C · P2/P3 | `@@autocommit`、`@@max_allowed_packet`、`SLEEP(0)` 返回文本类型；未加引号的列别名折为小写；普通 `UPDATE` 报告匹配行数而非变更行数（1.0 遗留） | 普通 `UPDATE` 与系统变量返回类型未修；`ON DUPLICATE KEY UPDATE` 与 `REPLACE` 的受影响行数已在本地提交 `9fe634e` 修复（未推送） |
| `V01` | C · 验证门 | 仅在 EL9 aarch64 上完成验证，尚未覆盖 x86_64、EL8/EL10、Debian/Ubuntu 及更多扩展重编 | 未完成 |

## 后续兼容性修复提交（本地未推送） {#follow-up}

在完成 A/B 类修复提交（`9dc937f`）后，本地 `main` 分支又连续提交了 22 个 MySQL 5.7 兼容性补丁（`cffcee6..407f15f`，将 `aux_mysql` 版本从 1.5 推进至 1.8）。这些提交目前均**未推送**至 `github.com/pgsty/openhalo`：

| 提交 | 内容 |
| --- | --- |
| `cffcee6` | 修复 `UPDATE ... JOIN` 后端崩溃及逗号连接形式的目标表匹配 |
| `9e5d0c6` | 执行 MySQL 可执行注释 `/*! ... */` 与 `/*!NNNNN ... */` |
| `27963ec` | 支持 `START TRANSACTION WITH CONSISTENT SNAPSHOT` |
| `da426c5` | 启用 MySQL 外键强制检查与级联动作，并支持 `FOREIGN_KEY_CHECKS=0` |
| `381c6b7` | 在 `SHOW` 与 `information_schema` 中保留 `DECIMAL(p,s)` 精度与小数位 |
| `510d65f` | 使 MySQL 事务只读模式与隔离级别设置在会话与下一事务上实际生效 |
| `92a181a` | 支持前缀索引 `KEY (col(n))`，避免长文本/二进制值插入超出 B-tree 上限 |
| `0bf5d13` | 映射建表与列定义中的 MySQL 排序规则名称，不再报错拒绝 |
| `345727f`、`7b90885`、`93a5510` | 支持 `#` 行注释、要求 `--` 后跟空白或控制字符，并正确应答 `EXECUTE` 后的尾部注释 |
| `a5d56cf` | 保持 `BINARY`、`VARBINARY`、`BLOB` 二进制字符串的逐字节无损存取 |
| `b30e931` | 支持 SQL 级 `PREPARE` / `EXECUTE` / `DEALLOCATE PREPARE` 与 `DO expr` |
| `1dcd0be`、`2375ce7`、`9fe634e` | 对齐 MySQL 的 `ON DUPLICATE KEY UPDATE` 与 `REPLACE` 行为（无唯一键时直接插入、未列出的列取新行值、受影响行数按 MySQL 规则计数） |
| `29163ec`、`e9bed46` | 基于会话级咨询锁实现 MySQL 5.7 用户级锁（`GET_LOCK`、`RELEASE_LOCK`、`IS_FREE_LOCK`、`IS_USED_LOCK`、`RELEASE_ALL_LOCKS`） |
| `87e6436`、`767a539` | 实现按表隔离的 MySQL 索引命名（物理索引名为 `k$<8位十六进制>`），并在 `SHOW INDEX` 中输出 `BTREE` / `HASH` |
| `ca9b302` | 将十六进制与位字面量作为兼具二进制串与数值语义的 `mysql.hexlit` 类型处理，新增 `HEX()` / `UNHEX()`，并在字符串字面量中保留 `\%` 与 `\_` |
| `407f15f` | 计算并存储 MySQL `VIRTUAL` 与 `STORED` 生成列，取代原先存 `NULL` 的占位行为 |
