---
title: "快速上手"
description: "从源码构建 OpenHalo 18，启动实例，并用 mysql 命令行和 psql 连接。"
weight: 10
icon: fa-solid fa-rocket
---

OpenHalo 18（`github.com/pgsty/openhalo`，tag `v18.6`）在同一棵源码树里构建 PostgreSQL 18.6、通用协议钩子和 `aux_mysql` 扩展。初始化完成后，实例同时在 5432 端口接待 PostgreSQL 客户端、在 3306 端口接待 MySQL 客户端，读写同一个数据目录。

## 从源码构建 {#build}

在 Enterprise Linux 9 上安装构建依赖与 MySQL 客户端：

```bash
sudo dnf install -y git gcc make bison flex perl \
  readline-devel zlib-devel libicu-devel openssl-devel mariadb
```

ICU 是必需依赖，`aux_mysql` 依靠 ICU 非确定性排序规则实现 MySQL 默认的大小写不敏感比较。强烈建议启用 OpenSSL：不带 `--with-openssl` 构建时，服务端无法为 `caching_sha2_password` 提供 TLS 或 RSA 公钥交换，MySQL 协议下的密码登录只能退回明文插件 `mysql_clear_password`。

克隆源码并使用 GNU `make` 编译安装：

```bash
git clone --branch v18.6 https://github.com/pgsty/openhalo.git
cd openhalo
./configure --prefix=/usr/local/pgsql --with-openssl
make -j"$(nproc)"
sudo make install
```

顶层 `make` 与 `make install` 会随 PostgreSQL 服务端一起编译并安装 `contrib/aux_mysql`。在 `v18.6` 上不要使用 Meson 构建：`contrib/meson.build` 尚未纳入 `aux_mysql`，会导致 `initdb` 因找不到预加载库而失败。

## 初始化并启动实例 {#init}

创建操作系统用户并初始化数据目录：

```bash
sudo useradd -m postgres
sudo mkdir -p /var/lib/openhalo
sudo chown postgres:postgres /var/lib/openhalo
sudo -iu postgres /usr/local/pgsql/bin/initdb -D /var/lib/openhalo/data
sudo -iu postgres /usr/local/pgsql/bin/pg_ctl -D /var/lib/openhalo/data -l /var/lib/openhalo/server.log start
```

`initdb` 生成的 `postgresql.conf` 已默认开启 MySQL 监听：

```ini
unix_socket_directories = '/tmp'
shared_preload_libraries = 'aux_mysql'
mysql.listener_on = true
mysql.port = 3306
mysql.halo_mysql_version = '5.7.32-log'
```

在 `v18.6` 中，实例完成恢复后会由后台进程在 `mysql.database`（默认 `postgres`）里自动执行 `CREATE EXTENSION IF NOT EXISTS aux_mysql`。首次建立 MySQL 连接前需等待该进程执行完毕；若要向 `postgres` 库执行 `pg_dump` 全量恢复，应先设置 `mysql.auto_create_extension = off` 以免与后台建扩展竞争。

## 从 MySQL 与 PostgreSQL 访问同一张表 {#query}

使用 `mysql` 命令行以初始超级用户 `postgres` 连入 3306 端口：

```bash
mysql -h 127.0.0.1 -P 3306 -u postgres
```

创建一个 MySQL 数据库和带 `AUTO_INCREMENT`、大小写不敏感 `VARCHAR` 的表：

```sql
CREATE DATABASE app;
USE app;
CREATE TABLE t (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(20)
);
INSERT INTO t (name) VALUES ('Alice'), ('bob');
SELECT * FROM t WHERE name = 'ALICE';
```

```text
+----+-------+
| id | name  |
+----+-------+
|  1 | Alice |
+----+-------+
```

使用 `psql` 连入 5432 端口，从 PostgreSQL 一侧读取同一张表：

```bash
/usr/local/pgsql/bin/psql -h 127.0.0.1 -p 5432 -U postgres -d postgres \
  -c "SELECT id, name FROM app.t ORDER BY id;"
```

```text
 id | name  
----+-------
  1 | Alice
  2 | bob
(2 rows)
```

一个 MySQL 数据库对应 `mysql.database`（`postgres`）里的一个 schema。由于 `aux_mysql` 会在该数据库里注册 47 个库级类型转换（cast），原生 PostgreSQL 应用建议放在其他数据库中。

## 开启远程密码登录 {#remote}

MySQL 连接同样遵循 `pg_hba.conf`，并直接校验 PostgreSQL `pg_authid` 中的 `scram-sha-256` 或 `md5` 凭据，同一个密码在两个端口通用。

1. 在 `/var/lib/openhalo/data/postgresql.conf` 中放开监听地址：

   ```ini
   listen_addresses = '*'
   ```

2. 在 `/var/lib/openhalo/data/pg_hba.conf` 中添加认证规则：

   ```text
   host    all    all    0.0.0.0/0    scram-sha-256
   ```

3. 重启实例使监听地址生效：

   ```bash
   sudo -iu postgres /usr/local/pgsql/bin/pg_ctl -D /var/lib/openhalo/data restart
   ```

4. 从任一协议创建用户，再通过 3306 端口远程登录：

   ```sql
   -- 在 mysql 命令行中：
   CREATE USER app_user IDENTIFIED BY 'ChangeMe_123';
   -- 或在 psql 中：
   CREATE ROLE app_user LOGIN PASSWORD 'ChangeMe_123';
   ```

   ```bash
   mysql -h <server-ip> -P 3306 -u app_user -p
   ```

全部 `mysql.*` 配置项见[参数](/docs/mysql/reference/parameters/)，TLS 与 RSA 密钥交换细节见[认证](/docs/mysql/reference/authentication/)。
