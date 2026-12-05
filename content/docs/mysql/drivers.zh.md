---
title: "客户端与驱动"
description: "核对登录、查询、服务端预处理与应用工作流的覆盖范围。"
weight: 40
---

## 一次连接能证明什么 {#clients}

下表使用 Rocky Linux 10 x86-64 上配套的 Mimus 19.0.1 完整内核与 `pg_mysql` 1.0。握手可确认协议通告；简单查询覆盖解析和一次结果集返回；应用用例进一步覆盖参数传递、写入、类型解码，或从第二个连接检查事务可见性。

| 客户端 | 登录与查询 | 实际完成的工作流 |
|---|---|---|
| MariaDB `mysql` 10.11.19 | TCP、验证证书的 TLS、持有 SCRAM 验证器的角色、选库、`@@version` | 普通用户建表并写读一行，原生 `psql` 读到相同的键和文本。 |
| PyMySQL 1.1.1 | 握手版本 `5.7.32-log`、`utf8mb4`、指定 schema | 订单用例完成参数化插入（`lastrowid=1`）、三行 `executemany`、聚合，以及 Python `Decimal`、`datetime` 解码。更新两行再回滚，按新状态计数为零；不存在的表报 1146。 |
| Go `database/sql` + go-sql-driver/mysql 1.9.3 | 跑通默认连接和 TLS | 核对服务端参数、生成键与行数、NULL、字节、十进制数、`parseTime=true` 的时间类型扫描、重复键 1062 和出错后复用；提交后第二个连接才看到写入。 |
| MySQL Connector/J 8.4.0 | 默认优先 TLS、强制 TLS、另测 RSA 登录及缓存登录 | `useServerPrepStmts=true` 下核对预处理时的元数据、生成键、BLOB/NULL、批处理与重复键；验证 `setAutoCommit(false)`、回滚、提交和重新开启自动提交。 |
| Oracle MySQL `mysqldump` 与 `mysql` 5.7.32 | 认证后选中用例 schema | 导出并回放支持的 DDL、视图、二进制与生成值、前缀主键和外键；恢复目标为 Mimus。[恢复步骤](/zh/docs/mysql/operations/#mysql-dump) |

## 连接应用 {#instance}

沿用起步示例的 schema 和角色，使用 TCP，并把应用 schema 作为 `database` 传入。下面的 Python 示例会提示输入口令。将 `MYSQL_CA` 设为受信任的 CA 文件，或回环示例中的公有证书。

```python
import os
from getpass import getpass
import pymysql

with pymysql.connect(host="127.0.0.1", port=3306, user="app_user",
                     password=getpass(), database="app", charset="utf8mb4",
                     ssl_ca=os.environ["MYSQL_CA"], ssl_verify_cert=True,
                     ssl_verify_identity=True) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT body FROM notes WHERE id=%s", (1,))
        print(cur.fetchone())  # ('hello',)
```

## 按应用实际模式核对预处理 {#prepared-statements}

PyMySQL 在这个示例中于客户端转义 `%s` 的取值，再发送文本 SQL。Go 驱动的默认参数路径与打开 `useServerPrepStmts=true` 的 Connector/J 使用二进制预处理协议。已实现 `COM_STMT_PREPARE`、`EXECUTE`、`CLOSE`、`RESET`、`SEND_LONG_DATA`。每次 prepare 接受一条 SQL。语句 reset 和连接级 `COM_RESET_CONNECTION` 作用不同：后者还会回滚活动事务并清理会话状态。使用 `COM_CHANGE_USER` 的连接池需要改为重建连接。

## 用业务驱动复核 {#mysql-suite}

记录驱动版本、TLS 模式、参数插值或服务端预处理、autocommit 与连接池重置行为。在临时 schema 中分别写入带引号的文本和含零字节的二进制列，核对类型与字节、重复键处理，再回滚并从第二个连接读取。本版会话事务用例通过 56 项检查。表中结论对应列出的版本；其他驱动、ORM 结构探测以及连接池仍需单独演练。
