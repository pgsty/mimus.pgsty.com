---
title: "安装与首次连接"
description: "安装配套 pg_mysql，启用监听，以应用用户身份写入第一行。"
weight: 10
---

本例使用全新的 Linux 实例、本机 PostgreSQL 管理员和 MariaDB 提供的 `mysql` 客户端。证书步骤需要 OpenSSL 命令行工具。两个端口都须空闲。完成后，应用用户拥有自己的 schema，可以自行建表读写。下面的 TLS 证书供本机回环连接使用。

## 安装配套内核和扩展 {#build}

准备包含 `mimus/`、`pg_mysql/` 和 `patch/19.0.1/` 的 19.0.1 源码工作区。下列命令使用完整内核提交，以及扩展基线提交与本版差异。19.0.1 清单固定了源码输入，未列出 RPM 或 DEB 包名；这一组合的二进制包仓库尚未验证。构建需要 C 工具链、GNU make、Git、Bison、Flex、Perl（含 FindBin）、pkg-config，以及 ICU、OpenSSL、readline 和 zlib 的开发文件。以构建用户从工作区根目录执行，安装前缀应为新的可写目录。已有完全匹配的内核时，将 `PREFIX` 设为其前缀，只构建配套扩展即可。
{#rpm}

```bash
set -e -o pipefail
SRC=$PWD
BUILD=$(mktemp -d)
PREFIX=/usr/mimus-19
mkdir "$BUILD/kernel" "$BUILD/mysql"
git -C "$SRC/mimus" archive 5c4c7d41e0d4fa34294a7685f97a67063d6e9af4 | tar -x -C "$BUILD/kernel"
git -C "$SRC/pg_mysql" archive 8ec69332d1bddae5691514af6fa799dfe6b62cf5 | tar -x -C "$BUILD/mysql"
(cd "$BUILD/mysql" && git apply "$SRC/patch/19.0.1/extensions/pg_mysql-local.diff")
(cd "$BUILD/kernel" && ./configure --prefix="$PREFIX" --with-icu --with-ssl=openssl && make -j4 && make install)
(cd "$BUILD/mysql" && make -j4 PG_CONFIG="$PREFIX/bin/pg_config" && make PG_CONFIG="$PREFIX/bin/pg_config" install)
"$PREFIX/bin/pg_config" --version
ls "$("$PREFIX/bin/pg_config" --sharedir)/extension/pg_mysql.control"
```

预期显示 `PostgreSQL 19.0` 和已安装的 control 文件路径。仅凭版本号无法识别打过补丁的内核。两次构建须使用同一前缀，运行数据库的系统用户须能读取和执行其中的文件。示例使用的系统前缀可由管理员预先为构建用户准备。[内核与扩展源码身份](/zh/docs/mysql/architecture/)

## 初始化实例、预加载并重启 {#init}

以操作系统用户 `postgres` 打开 shell，选择尚未使用的数据目录。本机原生套接字使用 peer 认证，回环 TCP 连接使用 SCRAM。先启动 PostgreSQL，再启用第二个监听端口。若在已有服务上操作，须保留其余预加载项，并使用该服务原有的重启命令。

```bash
export PATH=/usr/mimus-19/bin:$PATH
export PGDATA="$HOME/mimus-mysql-demo" PGHOST=/tmp PGPORT=5432
initdb -D "$PGDATA" -U postgres -E UTF8 --locale=C --auth-local=peer --auth-host=scram-sha-256
pg_ctl -D "$PGDATA" -l "$PGDATA/server.log" -w start
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=localhost \
  -addext 'subjectAltName=IP:127.0.0.1,DNS:localhost' \
  -keyout "$PGDATA/server.key" -out "$PGDATA/server.crt"
chmod 600 "$PGDATA/server.key"
cat >> "$PGDATA/postgresql.conf" <<'CONF'
shared_preload_libraries = 'pg_mysql'
listen_addresses = '127.0.0.1'
unix_socket_directories = '/tmp'
mysql.listen_addresses = '127.0.0.1'
mysql.port = 3306
mysql.database = 'postgres'
ssl = on
CONF
pg_ctl -D "$PGDATA" -l "$PGDATA/server.log" -w restart
psql -X -d postgres -c 'SHOW shared_preload_libraries'
```

预期返回 `pg_mysql`。预加载在实例重启时对整个集群生效，扩展的 SQL 对象则逐个 PostgreSQL 数据库安装。

## 用 psql 准备目标库和角色 {#setup}

在同一 shell 运行 `psql -X -v ON_ERROR_STOP=1 -d postgres`，以数据库超级用户执行以下命令。在提示处为新角色设置口令。新库默认向 `PUBLIC` 授予 `CONNECT`；若已撤销该权限，须向 `app_user` 授予 `CONNECT ON DATABASE postgres`。

```sql
CREATE EXTENSION pg_mysql;
SELECT extversion FROM pg_extension WHERE extname = 'pg_mysql';
CREATE ROLE app_user LOGIN;
\password app_user
CREATE SCHEMA app AUTHORIZATION app_user;
\q
```

扩展版本应为 `1.0`。本例所需的建表权限来自 `app_user` 对 `app` schema 的所有权。

## 用 mysql 写入，用 psql 读回 {#query}

在同一系统 shell 中，通过 TCP 以**普通数据库角色**登录，输入刚设置的口令。如果客户端使用其他系统账号，复制一份可读的公有证书给该账号，并调整 CA 路径。

```bash
mysql --protocol=TCP -h 127.0.0.1 -P 3306 -u app_user -p \
  --ssl-ca="$PGDATA/server.crt" --ssl-verify-server-cert app
```

在 `mysql` 提示符内对 `app` schema 执行以下语句。

```sql
SELECT DATABASE(), @@version, @@version_comment;
SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid();
CREATE TABLE notes (id INT PRIMARY KEY AUTO_INCREMENT, body VARCHAR(40) NOT NULL);
INSERT INTO notes (body) VALUES ('hello');
SELECT id, body FROM notes ORDER BY id;
```

实测 MariaDB 10.11.19 客户端依次返回 `app`、`5.7.32-log`、`OpenHalo 19.0.0 (PostgreSQL 19.0)`；TLS 检查返回 `1`。最后一条查询返回一行 `1 | hello`。输入 `exit`，再以数据库管理员身份走原生端口复核。

```bash
psql -XAt -d postgres -c 'SELECT id, body FROM app.notes ORDER BY id'
# 1|hello
```

## 从其他主机连接 {#remote}

将服务开放给应用之前，先配置监听网卡、HBA 规则、受信任 CA 与服务端证书身份。Oracle MySQL 和 MariaDB 客户端的 TLS 参数名称有差异。[认证与 TLS](/zh/docs/mysql/reference/authentication/#hba-tls)
{#remote-upgrade}
