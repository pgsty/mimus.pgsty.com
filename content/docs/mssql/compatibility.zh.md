---
title: "T-SQL 与客户端兼容性"
description: "按具体客户端操作、过程调用、类型精度、排序规则和回滚行为评估应用。"
weight: 40
---

## 哪些客户端操作已经验证？ {#clients}

| 客户端或 API | 实测结果 | 迁移应用时要核对什么 |
| --- | --- | --- |
| FreeTDS 1.5.18 `tsql`，TDS 7.4 | 在匹配的 Rocky x86-64 构建上完成口令登录、选择逻辑库、建表、两行数据读写、调用过程和 TLS 1.2 连接。 | 用生产驱动验证实际返回集和绑定参数的类型。 |
| Microsoft JDBC 8.2.2.jre8 `SQLServerBulkCopy` | 在早期连接试验所用的 PG19 集成构建上，将两个整数写入加密表，PG 端读得 2 和 40。批量测试使用回环地址和 `databaseName=master;encrypt=false`。 | 在服务端核验行数和值，再用部署时的 JDBC 版本、TLS 参数和真实列类型复测。 |
| FreeTDS 1.3.17 `freebcp` | 在独立 PG19 移植版及上游 beta 上，工具报告已复制两行，服务器拒绝批量报文，实际零行。 | 在目标端对账。可改用已有实测的 JDBC 批量路径，或先验证应用的参数化插入。 |
| `sqlcmd`、SSMS、.NET SqlClient、ODBC、Python 驱动 | 上游文档介绍了 SQL Server 客户端。本版 Mimus 尚无这些工具的完整应用或驱动套件结果。 | 按目标版本验证预编译 RPC、输出参数、结果集元数据、连接池复用与重置、取消和重连。 |

## 应用与 ORM 验证 {#applications}

r4 包含的 Babelfish 扩展修正在较早的 Debian 13 amd64 组件构建上与 SQL Server 17.0.5065.9（兼容级别 170）做过对照。147 个定向标量结果全部一致，覆盖 UTF-16 字节数、部分二进制和日期转换。EF Core SQL Server 8.0.11 配合 Microsoft.Data.SqlClient 5.1.6，以拥有业务 schema 的普通账号完成单行增删改查、乐观并发检查、分页、提交和回滚。

| 业务场景 | 实测结果与迁移动作 |
| --- | --- |
| 一次 `SaveChanges()` 申请四个生成键 | 默认生成的 `MERGE … OUTPUT` 执行失败。设置 `MaxBatchSize(1)` 后，四个不同的生成键分别对应四条已提交记录。 |
| 反向工程过滤唯一索引 | 驱动能读到唯一性，返回的过滤条件为空。迁移脚本应保留原来的索引谓词。 |
| 部署预检 | 在 `NOEXEC`、`SHOWPLAN_XML`、`FMTONLY` 和 SqlClient `SchemaOnly` 下，预检中的写操作实际写入了数据库。包含写操作的预检脚本应在隔离库中运行。 |

## 存储过程与批次 {#procedures}

先完成[两行数据的示例](/zh/docs/mssql/connect/#first-login)，用 FreeTDS `tsql` 以 `bbf_admin` 登录 `master`，分批提交过程定义和调用。实测中传入整数 `1`，得到 `amount = 40` 和返回状态 0。这条路径通过 SQL 批次调用 T-SQL 过程，驱动 RPC、输出参数和多结果集另需验收。

```sql
CREATE PROCEDURE dbo.mimus_lookup @id int AS
BEGIN
    SELECT amount FROM dbo.mimus_probe WHERE id = @id;
END;
GO
EXEC dbo.mimus_lookup @id = 1;
GO
```

盘点过程及其嵌套调用中的每个 `@table` 和 `#temp`，对照源应用的正常、报错和回滚路径。每个过程定义单独成批，`GO` 由客户端识别。应用通过驱动提交 SQL 字符串时，通常需要自行拆分批次。

控制聚簇索引和存储选项的 escape hatch 默认均为 `ignore`。迁入的 `PRIMARY KEY CLUSTERED` 或文件组子句可以通过解析，但物理布局会有差异。应核对实际索引及查询计划，对依赖特定锁行为或数据放置方式的过程单独设计。[上游 T-SQL 参数](https://github.com/babelfish-for-postgresql/babelfish_extensions/blob/a6e79da1b28c72e4801abbc9b58f946c10fcb6f9/contrib/babelfishpg_tsql/src/guc.c)

## 类型、字符串比较与视图 {#types}

| 场景 | 已观察到的行为 | 迁移处理 |
| --- | --- | --- |
| 时间精度 | 在前序四组件树上，`CAST('2000-01-01T12:34:56.1234567' AS datetime2(7))` 的纳秒部分为 `123457000`。SQL Server 的该类型可表示 100 纳秒。 | 如果时间的小数点后第七位用于区分键或确定事件顺序，另以整数或精确数值列保留源时间刻度。 |
| 持久视图中的 `ISNULL` | 在前序集成构建上，可空 `varchar(3)` 列以 `varchar(6)` 替代时，`ISNULL` 视图列保留首参数的长度修饰，`COALESCE` 列没有长度修饰。TDS 端拼接两列查询，NULL 行返回 `abcdef/abcdef`。SQL Server 文档说明替代值可能截短到首参数类型。 | 显式指定业务需要的结果宽度，用应用驱动同时核对**返回值和列元数据**。 |
| 排序规则与尾空格 | 服务器的默认排序规则为 `sql_latin1_general_cp1_ci_as`。PG19 对照中，原生 `text` 使用 `sys.bbf_unicode_cp1_ci_as` 和 `sys.bbf_unicode_cp1_cs_as` 时与同参数 ICU 的结果一致。CI、CS 对大小写的判断不同，两者都区分尾空格。T-SQL `varchar` 的相等比较忽略尾空格。 | 用含大小写、重音、组合字符和尾空格的数据回放连接、唯一键和排序。通过 PG 查询时保留预期类型及排序规则。 |
| 数值、货币、二进制与标识符类型 | 扩展提供 `money`、`uniqueidentifier`、`datetimeoffset`、`sql_variant` 等类型及转换。整数批量复制用例没有覆盖这些类型的线缆编码。 | 用真实导入通道往返检查小数位数、Unicode、原始字节、时区偏移、NULL 以及 variant 的基础类型。 |
| `TOP … PERCENT` 视图 | 前序 PG19 的四个 TDS 视图用例返回 5、7、4、3 行，覆盖普通查询、联合和 VALUES。 | 若业务依赖选中的子集，应在真实数据上核对排序及并列值。 |

[SQL Server datetime2](https://learn.microsoft.com/en-us/sql/t-sql/data-types/datetime2-transact-sql) · [SQL Server ISNULL](https://learn.microsoft.com/en-us/sql/t-sql/functions/isnull-transact-sql) · [Babelfish 上游类型定义](https://github.com/babelfish-for-postgresql/babelfish_extensions/tree/a6e79da1b28c72e4801abbc9b58f946c10fcb6f9/contrib/babelfishpg_common/sql)

## 事务与临时对象 {#transactions}

在 PG19 集成版的 heap 测试中，每种对象先写 7，再于显式事务内写 4 并回滚。批次内的 `@table` 保留两行，合计 11。局部 `#temp`、`SELECT INTO #temp` 和持久表均读回 7。批次结束也会结束表变量的作用域。业务若需跨批次读取，要据此选择对象，并确保连接仍在。默认加密访问方法还会影响这些对象能否创建。[T-SQL 临时对象的配置与落盘范围](/zh/docs/mssql/temporary-storage/)

在 PG19 三协议并发测试中，TDS 在 READ COMMITTED 下按整数主键更新一条被锁定的行。持锁者原地更新并提交，等待者能更新一行。若持锁者删除该行、以相同主键重插并提交，等待者影响零行，尽管新行仍在。heap 与 `tde_heap` 均观察到这一结果。请按源应用实际使用的 SQL Server 隔离配置，对照 `@@ROWCOUNT` 及重试逻辑。该并发测试未设置 SQL Server 实机对照。[PostgreSQL 事务隔离](https://www.postgresql.org/docs/19/transaction-iso.html)
