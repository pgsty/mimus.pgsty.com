---
title: "临时表、表变量与明文落盘"
description: "让同一 TDS 连接读写密表并使用三类临时对象，识别哪些关系文件和查询溢写可能含明文。"
weight: 44
---

**运行登录使用 `heap`、关闭强制加密，就能在同一条 TDS 连接上读写已加密的持久表，并照常使用表变量、`#` 临时表和 `SELECT INTO #`。** r4 中这三类 T-SQL 临时对象使用普通 PostgreSQL 堆存储。把密表中的一行复制到临时表，临时副本就可能以明文写入文件。[加密持久表的部署方法](/zh/docs/mssql/encrypted-tables/)

## 为运行登录选择配置 {#settings}

PG 管理员在物理库 `mimus` 为运行登录设置以下两项。重新建立到逻辑库 `vault` 的 TDS 连接后生效。若数据库默认已经是 `heap/off`，运行登录直接继承即可。部署登录可独立使用 `tde_heap` 和强制加密。

```sql
ALTER ROLE lab_user IN DATABASE mimus SET default_table_access_method = heap;
ALTER ROLE lab_user IN DATABASE mimus SET pg_tde.enforce_encryption = off;
```

在实际使用的 TDS 连接上核对有效值，尤其是连接池中的旧连接。

```sql
SELECT pg_catalog.current_setting('default_table_access_method'),
       pg_catalog.current_setting('pg_tde.enforce_encryption');
```

| 建表时的有效 AM | 强制加密 | 三类 T-SQL 临时对象 |
| --- | --- | --- |
| `heap` | `off` | 三类均可创建，临时关系使用普通 heap。 |
| `tde_heap` | `off` 或 `on` | 创建时报告 `Unexpected catalog OID 2601 referenced in ENR`。Babelfish 的私有临时目录无法登记对 `pg_am` 的依赖，系统没有自动回退到 heap。 |
| `heap` | `on` | pg_tde 的强制策略拒绝创建明文关系。 |

混合配置允许有持久 DDL 权限的登录创建明文业务表。若所有持久表都应加密，请将持久表 DDL 权限留给加密部署登录，只授予运行登录日常 DML 权限。[部署与运行权限](/zh/docs/mssql/encrypted-tables/#defaults)

## 回滚后能读到什么 {#rollback}

在干净的 `heap/off` 连接中，把下面的表变量示例作为一个批次发送。先写 7，再在事务内写 4 并回滚，最后得到 **11**。另外两种对象的同样操作各得到 **7**。

```sql
DECLARE @t TABLE (id int);
INSERT INTO @t VALUES (7);
BEGIN TRANSACTION;
INSERT INTO @t VALUES (4);
ROLLBACK TRANSACTION;
SELECT SUM(id) FROM @t;
```

| 对象 | 单独一批的起始语句 | 回滚后的合计 |
| --- | --- | --- |
| 表变量 | `DECLARE @t TABLE(id int); INSERT INTO @t VALUES (7);` | 11，本批次中仍能读到两行。 |
| 局部临时表 | `CREATE TABLE #t(id int); INSERT INTO #t VALUES (7);` | 7，第二次插入已撤销。 |
| 临时 `SELECT INTO` | `SELECT CAST(7 AS int) AS id INTO #s;` | 7，第二次插入已撤销。 |

四项候选的发行版和断言版均通过上述用例。约束错误由 `TRY/CATCH` 捕获后，同一连接还能执行下一条语句。存储过程返回时，仍打开的游标可以继续读旧 `#` 表。调用方随后建立的同名表有自己的数据。[作用域修复](/zh/docs/reference/patches/mssql/#tde-increments)

## 临时数据写到哪里 {#disk}

| 写入位置 | 磁盘上可能看到的内容 |
| --- | --- |
| `@t`、`#t`、`SELECT INTO #t` 的 heap 关系文件 | 三类都可能含行值。一次独立测试分别写入 20,000 行，在挂载的文件系统中从三份临时关系文件都找到了各自的测试值。 |
| 查询产生的临时文件 | 在 PG 上对已加密的持久表排序，实测在 4,710,400 字节的溢写文件中读到了明文测试值。表的 pg_tde 密钥不覆盖这类文件。 |

当前产品接受上述明文。给临时关系单独使用 `tde_heap` 还需要在事务回滚、作用域退出和最终文件清理之间保护其访问方法，排序等执行器溢写仍有独立的写盘路径。这是本轮将临时对象留在 heap 上的原因。[pg_tde 的加密边界](/zh/docs/tde/upstream/index/tde-limitations/)

若部署要求保护**离线介质**，验证过的方案将整个 `PGDATA` 放在 LUKS2 加密卷上，实验使用默认临时表空间并禁止服务容器使用 swap。实测底层卷未命中上述标记，解锁挂载后有文件读取权限的人仍可读到明文。使用其他表空间时，保护范围须包括实际存放临时关系和溢写文件的卷，也要处理 swap。若要求这些文件在挂载后本身仍为密文，本构建不满足该要求。SQL Server 用户库启用 TDE 时 `tempdb` 自动加密，迁移时要单独核对这项差异。[Microsoft 的 TDE 与 tempdb 说明](https://learn.microsoft.com/en-us/sql/relational-databases/security/encryption/transparent-data-encryption?view=sql-server-ver17)
