---
title: "迁移与恢复"
description: "演练逻辑迁移，核对恢复后的对象与加密存储。"
weight: 50
---

## 规划迁移 {#migration}

在新的目标集群中安装配套内核、模块和扩展 SQL，按逻辑方式迁移应用对象与数据。旧 OpenHalo 数据目录、从该版本线执行物理 `pg_upgrade`、原地 `ALTER EXTENSION aux_mysql UPDATE`，均不在此次全新安装 `pg_mysql` 1.0 的支持范围内。保留原始 DDL，旧库目录可能已丢失前缀长度、二进制列宽或生成表达式。

除了业务数据，还要分别盘点 PostgreSQL 角色、属主、授权与跨 schema 依赖。引用旧扩展名或 C 库的应用对象需要转换。导入前确定 uint64、时长、零日期、ENUM/SET、NUL 与排序键各自如何表示。[实际差异与替代办法](/zh/docs/mysql/compatibility/#semantics)

## 恢复 PostgreSQL 原生逻辑备份 {#native-dump}

在同版 Mimus 上演练时，使用配套的 PostgreSQL 19 工具。以下示例在起步实例上，以数据库管理员身份通过原生本地套接字，将业务 schema `app` 恢复到新库中。`app_user` 已存在于同一集群；若目标是另一集群，先按审查后的定义建立角色和授权。单独导出一个 schema 时，还须收集其外部依赖。

```bash
pg_dump -Fc -n app -f app.dump postgres
createdb restore_check
psql -X -v ON_ERROR_STOP=1 -d restore_check -c 'CREATE EXTENSION pg_mysql'
pg_restore --exit-on-error --single-transaction -d restore_check app.dump
psql -XAt -d restore_check -c 'SELECT id, body FROM app.notes ORDER BY id'
# 1|hello
```

保留 MySQL 对象的安全标签与元数据触发器，包括待绑定外键，并保留属主和审查后的权限。可以用原生 `psql` 检查 `restore_check`；MySQL 监听仍将连接送入原来配置的数据库。若要在另一个目标上验证恢复后的 MySQL 行为，应将隔离实例的 `mysql.database` 指向恢复库，再重新连接。

## 恢复 MySQL 文本转储 {#mysql-dump}

19.0.1 的转储回放实测使用 Oracle MySQL **5.7.32** 工具。导出前先查 `mysqldump --version`。同名工具可能存在差异，例如 MariaDB 10.5 的转储程序可能将生成列值写入 INSERT，恢复时不能直接插入。演练期间暂停源端写入和 DDL，或采用另行验证的一致性快照。示例使用 TCP 和交互口令，需按源、目标端实际情况提供 TLS 身份验证参数与 CA。

```bash
set -e
mysqldump --protocol=TCP -h "$SOURCE_HOST" -P 3306 -u app_user -p \
  --ssl-mode=VERIFY_IDENTITY --ssl-ca="$SOURCE_CA" \
  --no-tablespaces --skip-lock-tables --hex-blob --skip-triggers app notes > notes.sql
mysql --protocol=TCP -h "$TARGET_HOST" -P 3306 -u app_user -p \
  --ssl-mode=VERIFY_IDENTITY --ssl-ca="$TARGET_CA" app < notes.sql
```

这两条命令**只复制起步示例的表**。该表仅有 pg_mysql 为自增维护的触发器。Oracle 5.7.32 默认导出触发器时，在写出行数据后以状态码 2 退出，留下不完整文件。使用 `--skip-triggers` 后导出返回 0，建表 DDL 重建自增行为，恢复后首次新增行取得 ID 2。回放前务必检查导出退出码。含业务触发器的表应使用原生归档，或逐项转换、重建并验证业务触发器。下面的整 schema 用例保留了默认的触发器导出设置。

在新的目标实例安装扩展，并为属主创建空的 `app` schema。导出角色须能读取对象和视图定义，恢复角色须能创建对象及写入数据。转储经 MySQL 端口回放，以正确解析引号、可执行注释和会话变量。实测中，**两种**恢复路径都保住了二进制字节、生成值、视图及前缀主键。恢复后还验证了拒绝新增孤儿行、保留历史孤儿行、缺失父表后续绑定及级联删除。此次未在独立的 Oracle MySQL 服务器上恢复该转储。

## 检查加密表 {#storage-options}

使用 `ENCRYPTION='Y'` 前，预加载 `pg_tde` 与 `pg_mysql`，在目标 PostgreSQL 库中安装两者，并配置密钥提供方和主密钥。MySQL 子句据此选择表访问方法。回显的 `ENGINE=InnoDB` 是兼容写法，实际存储应查 PostgreSQL 表访问方法和加密标志。逻辑转储中含可读数据，备份文件需要单独保护。恢复目的端须先配置密钥，完成后检查实际加密状态。[PG TDE 配置与密钥管理](/zh/docs/tde/)

```sql
CREATE TABLE sealed (id INT PRIMARY KEY) ENCRYPTION='Y';
INSERT INTO sealed VALUES (7);
CREATE TABLE sealed_copy LIKE sealed;
SHOW CREATE TABLE sealed;
SELECT id FROM sealed;
```

在 `mysql` 中，表定义含 `ENCRYPTION='Y'`，读回行为 `7`。在原生 `psql -d postgres` 中，以下查询分别返回 `notes | heap | f`、`sealed | tde_heap | t`、`sealed_copy | tde_heap | t`、`sealed_pkey | btree | t`。主键索引显示的是索引访问方法，要另外查看加密标志。

```sql
SELECT c.relname, a.amname, pg_tde_is_encrypted(c.oid)
FROM pg_class c JOIN pg_am a ON a.oid = c.relam
WHERE c.relnamespace = 'app'::regnamespace
  AND c.relname IN ('sealed', 'sealed_copy', 'sealed_pkey', 'notes')
ORDER BY 1;
```

完整内核的双节点联测还通过 TDS 读回 MySQL 写入，通过 MySQL 读回 TDS 写入；两端的表和主键索引都已加密。显式指定 `ENCRYPTION='N'` 请求使用 heap，仍受数据库加密策略约束。应使用业务实际的密钥提供方演练恢复；上面的逻辑转储回放用例使用普通表。

## 切换与回退 {#cutover}

1. 在独立目标实例演练。核对行数、键范围、二进制 `HEX`、按目标排序规则产生的重复键、孤儿数、生成值、下一自增值、属主及应用授权。用业务驱动各做一次提交和回滚。
2. 暂停源端写入，等在途事务结束，导出最终一致的数据并重新比对。MySQL GTID 复制不可用（`@@gtid_mode='OFF'`、两个 GTID 集合均为空），PostgreSQL WAL 位置无法接续 MySQL GTID 流。
3. 切换应用连接并保留源库和备份。目标尚无新写入时，可以将客户端切回源库。目标一旦有新提交，须先停写并对账迁回增量，再开放源端写入。
