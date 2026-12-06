---
title: "SQL 与类型兼容"
description: "对照写入结果、类型范围、排序规则、事务可见性与约束。"
weight: 30
---

本页示例使用普通 MySQL 连接，在临时 schema 中执行。原生 PostgreSQL 连接可以读到同一组行；解析规则、事务边界与驱动返回类型取决于所用入口。

## r4 的应用验收 {#candidate}

Debian 13 amd64 候选版在 5.7 配置下通过 181/181 项应用检查，在 8.0 配置下通过 204/204 项，对照库为 Oracle MySQL 5.7.44 和 8.0.46。两组还各通过 56 项事务检查和 85 项全局只读检查。本次修订暂缓了基于 PostGIS 的 MySQL 空间类型适配。

核对旧库时，可以检查两个值。r4 的 `MICROSECOND('13:14:15.123456')` 返回 `123456`，`WEEK('2024-02-29', 0)` 返回 `8`。若旧库的存储生成列使用了周数计算，应逻辑恢复到全新的 r4 数据库，再比对重新计算的值。[迁移与核对数据](/zh/docs/mysql/operations/)

## 两个入口的 SQL 语义 {#dialect}

| 操作 | 19.0.1 的 MySQL 行为 | 迁移影响 |
|---|---|---|
| 建表与改列 | 支持反引号、内联 `KEY`、`AUTO_INCREMENT`、`MODIFY`、`CHANGE`。自增列由 PostgreSQL identity 序列实现。 | 导入显式键值后核对下一个生成值。变更默认值或生成表达式后实际写入一行。 |
| 查询与联表更新 | 支持反引号、`LIMIT offset,count`、单目标 `UPDATE … JOIN` 和单目标联表删除。`DELETE target FROM … JOIN` 支持内连接，也支持目标位于外连接可空侧。 | 目标位于外连接保留侧时返回错误 1235。迁移时改写这种情况及多目标写入，并核对受影响行数和提交后的数据。 |
| 处理重复键 | `ON DUPLICATE KEY UPDATE` 检查唯一键。`REPLACE` 删除冲突行并插入新行，应用列默认值，也可能触发外键动作和触发器。 | 需要保留未指定的列或引用行时，用显式更新。普通 `UPDATE` 统计匹配行，含值未改变的行。 |
| 使用布尔或整数条件 | `SELECT 1 WHERE 1` 返回 `1`，向 `INT` 列写入 `1=1` 得到 `1`。原生 `psql` 会拒绝整数条件（SQLSTATE 42804）。 | 跨方言查询使用 `WHERE flag <> 0`。原生整数与布尔互转需要显式转换。扩展另行定义的一些类型和转换在整个库中可见。 |
| 查看或回放定义 | `SHOW CREATE TABLE`、`SHOW COLUMNS` 和 `SHOW INDEX` 提供 MySQL 侧定义。`information_schema`、`SHOW STATUS` 和系统变量仅覆盖部分接口。 | 在临时 schema 中重放 DDL，并从原生目录核对约束和物理存储。 |

以下四次写入实测分别影响 `1、1、2、2` 行。最终行为 `(1,9)`：替换后，未指定的列使用了默认值。

```sql
CREATE TABLE counters (id INT PRIMARY KEY, v INT DEFAULT 9);
INSERT INTO counters VALUES (1,7);
UPDATE counters SET v=7 WHERE id=1;
INSERT INTO counters VALUES (1,8) ON DUPLICATE KEY UPDATE v=8;
REPLACE INTO counters (id) VALUES (1);
SELECT * FROM counters;
```

## 类型、字节与排序规则 {#semantics}

| 源值或 DDL | 示例库中的实际结果 | 替代表示或核对办法 |
|---|---|---|
| `CREATE TABLE ids(k BIGINT UNSIGNED)`，再 `INSERT INTO ids VALUES(9223372036854775808)` | 报 1264，表仍为空。目标域范围为 0 到 9223372036854775807。 | 需完整 uint64 范围时，可改用带上下界约束的 `DECIMAL(20,0)`，同时调整驱动解码、键生成及外键。 |
| `CREATE TABLE cents(n DECIMAL)`，插入 `1.6` | 读回 `n` 为 `2`，省略精度的声明表示 `DECIMAL(10,0)`。 | 显式指定精度和标度。原生无精度限制的 numeric 导出时可能以 `decimal(65,30)` 报告，并伴有警告。 |
| 向 `TEXT` 写入 `0x610062`，再写入 `VARBINARY(4)` | 文本列遇 NUL 报 1366，二进制列的 `HEX(binary_column)` 返回 `610062`。`BINARY(n)` 还会在末尾补零。 | 需要保存任意字节的负载应使用二进制列，比较 `HEX()`、长度和末尾零字节。 |
| 向 `TIME` 写入 `'27:30:00'`，或执行 `CAST('0000-00-00' AS DATE)` | 两者都报 1292。这里的时间列表示一天中的时刻。 | 有符号时长可存为整数微秒，或显式转换为 PostgreSQL `interval`。零日期按业务约定映射为其他值或 NULL。 |
| `CREATE TABLE e(v ENUM('a','b'))` 或 `CREATE TABLE s(v SET('a','b'))` | 在新库中均报 1091。 | 按成员约束和排序需求，改用带检查约束的文本、字典表或显式位掩码。 |
| `CREATE TABLE calc(i INT, twice INT AS(i*2) VIRTUAL)`，写入 `i=4` | 读回 `(4,8)`。`VIRTUAL` 和 `STORED` 均在写入时物化。 | 使用确定性表达式，导入后比对存储值，并计入存储与写入开销。 |

### 重建唯一键前先比较字符 {#collation}

字符串按 UTF-8 存储和返回。`SET NAMES` 更新会话字符设置，其他编码可能近似映射并报 1105 警告。应先显式转换源端旧编码的字节，再核对解码结果。

`utf8_general_ci` 和 `utf8mb4_general_ci` 对应同一种 general-ci 实现，`utf8_bin` 和 `utf8mb4_bin` 对应同一种二进制排序实现，两者都采用 PAD SPACE。其他 MySQL 排序规则名以 `_ci` 结尾时映射为 general-ci 权重，其余后缀映射为二进制顺序，可能改变特定语言的等价关系、排序、唯一性及重复键的处理结果。字面量也可能与列值表现不同：在本例 C locale 数据库中，`SELECT 'a'='A'` 返回 `0`。

```sql
CREATE TABLE labels(v VARCHAR(20) COLLATE utf8mb4_unicode_ci UNIQUE);
SHOW WARNINGS;
SHOW CREATE TABLE labels;
INSERT INTO labels VALUES ('A');
INSERT INTO labels VALUES ('a');
```

实测警告码为 1105，回显的有效定义包含 `utf8mb4_general_ci`，最后一次插入报 1062。先将候选键导入不带唯一索引的暂存表，按目标排序规则和实际前缀长度分组查重，处理冲突后再建唯一索引。

## 事务边界与快照 {#transactions}

在 MySQL 会话关闭 autocommit 后，通过 `COMMIT` 和 `ROLLBACK` 划分业务事务。DDL、再次 `BEGIN` 和打开 autocommit 都可能提交之前的写入。在临时 schema 执行 `BEGIN; INSERT INTO counters VALUES (2,7); CREATE TABLE boundary(i INT); ROLLBACK;` 后，行 2 和新表都保留。把变更表结构与预期可回滚的业务写入分开。原生 PostgreSQL 会话继续使用 PostgreSQL 的事务性 DDL 和出错行为。

在 MySQL 入口，READ UNCOMMITTED、READ COMMITTED 和**可写的 REPEATABLE READ** 都使用 PostgreSQL 语句级快照。只读 REPEATABLE READ 和一致性快照保留事务级快照。可用两个连接验证：建表 `meter(id INT PRIMARY KEY,v INT)` 并写入 `(1,10)`。A 执行 `SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ`，开启下列事务并读取 `v`；B 提交 `UPDATE meter SET v=20 WHERE id=1`，A 再读。每轮前将值恢复为 10。

| A 的事务起始语句 | 第一次读 | 第二次读 |
|---|---:|---:|
| `START TRANSACTION READ WRITE` | 10 | 20 |
| `START TRANSACTION READ ONLY` | 10 | 10 |
| `START TRANSACTION WITH CONSISTENT SNAPSHOT` | 10 | 10 |

报表需要稳定视图时显式请求快照。并发写入遇 1213 / SQLSTATE 40001 时须重试整笔事务。SERIALIZABLE 使用 PostgreSQL 隔离语义。这里没有 InnoDB 间隙锁。`LOCK TABLES` 和 `UNLOCK TABLES` 能执行，但不会取得表锁或提交事务；需要排他切换时应停写。

## 索引与外键 {#constraints}

长度适当的完整键可使用原生 B-tree。真正的前缀键如 `PRIMARY KEY(k(3))` 对前缀施加唯一性：转储恢复实测中，已存在 `abc1` 时再插入 `abcZ` 报 1062。前缀索引与超长索引要回表复查，不能提供仅索引扫描或排序输出。MySQL 索引提示会被接受并忽略。应检查原生执行计划，用业务键值分布实测。

表级 `FOREIGN KEY(i) REFERENCES parent(i)` 要求父键类型匹配，且有主键或唯一约束。父表仅有普通 `KEY(i)` 时实测创建失败（SQLSTATE 42830）。为父键加唯一约束前先查重。启用检查时新增孤儿行报 1452；重新开启检查不会回查已有孤儿行，批量导入后应做反连接校验。

`SET FOREIGN_KEY_CHECKS=0` 作用于当前会话。本版逐条外键检查：只有具备**引用表（子表）的属主权限**或超级用户身份，才能跳过该约束。其他角色仍受约束及父侧动作限制，并会收到警告。SECURITY DEFINER 中仍执行检查。先于父表创建的待绑定外键，在绑定时仍需相应父表权限。原生备份要保留记录其元数据的触发器。

## 预处理语句 {#prepared-statements}

下面的 SQL 级预处理实测返回 `42`。线缆协议级的服务端预处理另走一条路径。Go 和 JDBC 用例使用了二进制参数，核对了返回类型、错误及出错后的连接复用。[驱动结果与设置](/zh/docs/mysql/drivers/#prepared-statements)

```sql
PREPARE n FROM 'SELECT ? + 1';
SET @x = 41;
EXECUTE n USING @x;
DEALLOCATE PREPARE n;
```

## 核对业务连接 {#clients}

CLI 登录成功可以确认可达性。HBA 认证方式与 TLS 见[认证配置](/zh/docs/mysql/reference/authentication/)；JDBC 和 Go 的参数模式、返回类型、生成键及错误后的连接复用见[已测客户端](/zh/docs/mysql/drivers/)。
{#connections}

除 SQL 差异外，GTID 复制与存储过程也会影响切换方案。[已知限制与排障](/zh/docs/mysql/status/)
{#gaps}
