---
title: "测试"
description: "预加载 aux_mysql 的 PostgreSQL 回归、MySQL 测试套件、驱动、sysbench 与扩展检查。"
weight: 20
icon: fa-solid fa-vial
---

OpenHalo 18 同时包含上游 PostgreSQL 回归测试（默认在预加载 `aux_mysql` 的状态下运行）以及位于 `contrib/aux_mysql/tests/` 下的 MySQL 协议测试套件。

## PostgreSQL 回归与隔离测试 {#pg-regress}

在编译好的源码树根目录下，运行标准 PostgreSQL 回归测试与隔离测试：

```bash
# 核心 SQL 回归测试（PG 18.6 共 231 项）
make check EXTRA_REGRESS_OPTS="--temp-config=/path/to/no-mysql-port.conf"

# 隔离测试（PG 18.6 共 122 项）
make -C src/test/isolation check
```

由于 `postgresql.conf.sample` 默认开启了 `shared_preload_libraries = 'aux_mysql'` 和 `mysql.port = 3306`，在同一台机器上启动多个临时测试实例时，建议通过 `--temp-config` 传入包含 `mysql.port = 0` 的临时配置文件，避免各实例争用 3306 端口。

## 初始化 MySQL 测试实例 {#instance}

辅助脚本 `contrib/aux_mysql/tests/kernel_instance.sh` 会初始化数据目录、配置 `aux_mysql`、创建测试账号 `dbuser_mysql`，并在 `postgres` 库内创建 `test` schema：

```bash
contrib/aux_mysql/tests/kernel_instance.sh <prefix> <pgdata> <pgport> <mysqlport>
```

例如：

```bash
contrib/aux_mysql/tests/kernel_instance.sh /usr/local/pgsql /tmp/oh18-data 5432 3306
```

## 运行自带 MySQL 测试套件 {#mysql-suite}

针对运行中的测试实例执行 `contrib/aux_mysql/tests/run.sh`：

```bash
PGBIN=/usr/local/pgsql/bin PGPORT=5432 MYSQL_PORT=3306 \
  contrib/aux_mysql/tests/run.sh
```

`run.sh` 依次执行五个阶段的测试：

1. **冒烟 SQL 脚本（`m1_pgsyntax.sql`–`m4_more.sql`）**：基础 DDL、DML 以及 PostgreSQL/MySQL 语法检查。
2. **期望输出比对脚本（`p*_*.sql` 比对 `expected/*.out`）**：逐行比对事务、排序规则、`AUTO_INCREMENT`、`SHOW` 命令及上游同步提交（`p5_upstream.sql`）的实际输出。
3. **PyMySQL 应用测试（`app_pymysql.py`）**：从 Python 客户端验证连接建立、查询与参数绑定。
4. **底层二进制协议测试（`stmt_raw.py`）**：在报文层直接测试 `COM_STMT_PREPARE`、`COM_STMT_EXECUTE`、`COM_STMT_SEND_LONG_DATA`、`COM_STMT_RESET` 与 `COM_STMT_CLOSE`。
5. **CLI 与驱动测试**：依次验证 `caching_sha2_password` 的 RSA 完整认证、快速认证缓存、TLS（`--ssl`）、错误口令拒绝（`ERROR 1045`）、`mysqlslap` 并发查询，并在安装了 Go 与 Java 工具链及测试程序时运行 Go（`go-sql-driver/mysql`）与 Java（Connector/J）驱动测试。

> [!NOTE]
> 在 `v18.6`（`60e7a225`）中，`run.sh` 对 `m1`–`m4` 仅打印 `ERROR` 数量而不置失败退出码，且在缺少预编译的 Go / Java 测试二进制文件时会静默跳过对应阶段（`G01`）。本地提交 `9dc937f`（未推送）已修正 `run.sh`：对非预期的 `m1`–`m4` 错误判失败、现场重编 Go 与 Java 驱动测试，并在缺少依赖时返回退出码 `2`。

## 运行 sysbench {#sysbench}

使用 `contrib/aux_mysql/tests/sysbench.sh` 运行 OLTP 基准场景：

```bash
MYSQL_PORT=3306 contrib/aux_mysql/tests/sysbench.sh
```

脚本依次执行 `oltp_point_select`、`oltp_read_only`、`oltp_read_write` 与 `oltp_write_only`。除检查脚本是否跑完外，还应关注输出中的 `ignored errors` 计数：在并发写场景（`oltp_read_write` 与 `oltp_write_only`）下，PostgreSQL 的 MVCC 与行锁模型会产生死锁或串行化重试，而 InnoDB 在相同场景下表现为间隙锁等待。

## 检查第三方 PostgreSQL 扩展 {#ecosystem}

使用 `eco_check.sh` 验证第三方 PostgreSQL 扩展在与 `aux_mysql` 同时预加载时能否正常安装并通过冒烟测试：

```bash
ECO_ROOT=/tmp/eco ECO_PRELOAD=aux_mysql \
  contrib/aux_mysql/tests/ecosystem/eco_check.sh <extension-name> <prefix> <pgport>
```

2026-11-07 审查的完整测试统计见[状态](/docs/mysql/status/)。
