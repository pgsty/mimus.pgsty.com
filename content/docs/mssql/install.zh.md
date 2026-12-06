---
title: "安装与初始化"
description: "配齐内核和扩展，在一个物理数据库中通过 psql 完成初始化。"
weight: 10
aliases: [/docs/mssql/abi/]
---

## 核对安装 {#components}

在 Linux 上使用[匹配的 Mimus 内核和扩展](/zh/docs/mssql/#version)。单看 PostgreSQL 19 版本号无法识别打过补丁的 ABI。从源码构建时，先编译完整内核，启用 ICU、OpenSSL、libxml2 和 libuuid 支持，安装同一源码树的 `contrib/uuid-ossp`。再用**这套内核**的 `pg_config` 和对应的 `PG_SRC` 编译四个 Babelfish 模块。T-SQL 解析器依赖 Java、CMake 和 ANTLR 4.13.2 C++ runtime。上游独立移植版和 Mimus 集成版使用的 TDS 接口有差异。[上游构建说明](https://github.com/babelfish-for-postgresql/babelfish_extensions/blob/a6e79da1b28c72e4801abbc9b58f946c10fcb6f9/contrib/README.md)

| 扩展 | SQL 版本 | 职责与依赖 |
| --- | --- | --- |
| `babelfishpg_common` | 7.0.0 | 提供 `sys` 中的 SQL Server 类型、转换和排序规则。control 文件未声明其他扩展依赖，但其货币函数需要加载 money 的共享库。 |
| `babelfishpg_tsql` | 7.0.0 | 提供 T-SQL 解析器、过程语言、函数、系统目录及初始化过程。依赖 `babelfishpg_common`、`uuid-ossp`。 |
| `babelfishpg_tds` | 1.0.0 | 负责 TDS 监听、登录和报文。服务器启动时预加载库，随后在目标库创建 SQL 扩展。依赖 `babelfishpg_tsql`。 |
| `babelfishpg_money` | 1.1.0 | 独立的定点货币扩展。实测安装路径显式创建它，安装 TDS 的依赖链不会自动带上它。 |

## 启动空实例 {#cluster}

以下步骤适用于全新的隔离 Linux 主机或容器，5432 和 1433 端口均空闲。以操作系统用户 `postgres` 运行 shell，把 Mimus 的 `bin` 目录放在 `PATH` 首位。后续沿用这个 shell，`PGHOST` 指向本次实例的私有 Unix 套接字。最后一条命令应报告 `server started`。

```sh
export PGHOST="$(mktemp -d)" PGPORT=5432 PGUSER=postgres
export PGDATA="$PGHOST/data"
initdb -D "$PGDATA" -U postgres --encoding=UTF8 --locale=C.UTF-8 \
  --auth-local=peer --auth-host=scram-sha-256 \
  -c "unix_socket_directories=$PGHOST"
pg_ctl -D "$PGDATA" -l "$PGHOST/server.log" -w start
```

## 通过 psql 配置目标库 {#configure}

以集群超级用户 `postgres` 连接 **PostgreSQL** 端口。先在 shell 打开交互式 `psql`，再在其提示符下执行 SQL 和反斜杠命令。`\password` 提示时输入两次新口令，稍后用这个口令登录 TDS。

```sh
psql -X -v ON_ERROR_STOP=1 -d postgres
```

```sql
ALTER SYSTEM SET shared_preload_libraries = 'babelfishpg_tds';
ALTER SYSTEM SET listen_addresses = '127.0.0.1';
ALTER SYSTEM SET babelfishpg_tds.port = '1433';
ALTER SYSTEM SET babelfishpg_tsql.database_name = 'wire';
CREATE ROLE bbf_admin LOGIN CREATEDB CREATEROLE INHERIT;
\password bbf_admin
CREATE DATABASE wire OWNER bbf_admin;
ALTER DATABASE wire SET babelfishpg_tsql.migration_mode = 'single-db';
\q
```

预期依次看到 `ALTER SYSTEM`、`CREATE ROLE`、`CREATE DATABASE` 和 `ALTER DATABASE`。`bbf_admin` 是物理数据库属主，也将成为首个 T-SQL 管理员。实测中它的 `rolsuper = false`。应用另建登录名和数据库用户。示例的预加载列表适用于空实例，已有集群添加 `babelfishpg_tds` 时须保留其他必需库。

以操作系统用户 `postgres` 编辑 `$PGDATA/pg_hba.conf`，在通用 host 规则**之前**加入下列记录。数据库字段填写物理库 `wire`。此处的回环地址口令规则仅供本机练习。远程连接请配置[带证书校验的 TLS](/zh/docs/mssql/connect/#tls)。

```text
host  wire  bbf_admin  127.0.0.1/32  password
```

以实例的操作系统属主重启服务，加载 TDS 库并绑定端口。这两项改动都需要重启。新建的 `wire` 连接也会读到数据库级的迁移模式。请在初始化前选定模式。[两种模式的映射](/zh/docs/mssql/mapping/#modes)

```sh
pg_ctl -D "$PGDATA" -l "$PGHOST/server.log" -w restart
psql -X -v ON_ERROR_STOP=1 -d wire
```

## 初始化物理库一次 {#initialize}

在新开的 `psql` 中，以 PG 超级用户 `postgres` 在 `wire` 库执行以下命令。三个参数的预期值依次是 `babelfishpg_tds`、`wire`、`single-db`。允许修改系统目录的设置仅作用于当前会话。`CASCADE` 自动安装三项依赖。末尾查询应列出上表四项扩展及 `uuid-ossp 1.1`。

```sql
SHOW shared_preload_libraries;
SHOW babelfishpg_tsql.database_name;
SHOW babelfishpg_tsql.migration_mode;
SET allow_system_table_mods = on;
CREATE EXTENSION babelfishpg_money;
CREATE EXTENSION babelfishpg_tds CASCADE;
GRANT ALL ON SCHEMA sys TO bbf_admin;
CALL sys.initialize_babelfish('bbf_admin');
RESET allow_system_table_mods;
SELECT extname, extversion FROM pg_extension
WHERE extname LIKE 'babelfishpg_%' OR extname = 'uuid-ossp' ORDER BY extname;
\q
```

`CALL` 创建集群级角色和内置逻辑库 `master`、`tempdb`、`msdb`。传入的角色必须是当前物理库的属主。执行成功后，用 `bbf_admin` 连接 TDS 端口。[首次 TDS 连接](/zh/docs/mssql/connect/) · [上游初始化过程](https://github.com/babelfish-for-postgresql/babelfish_extensions/blob/a6e79da1b28c72e4801abbc9b58f946c10fcb6f9/contrib/babelfishpg_tsql/sql/ownership.sql)

## 从配对源码构建 {#build}

使用 r4 内核和配套的 Babelfish 扩展源码。从 Babelfish 提交 `99c35f5ebb80` 开始时，在新的检出目录中用 `git apply --index` 依次应用 r4 的七份扩展补丁（`001`、`004`、`010`、`011`、`012`、`013`、`014`）。以下命令核对暂存区中的源码树，也适用于已提交的同一源码树。r4 内核本身已包含 400、401 两层。[配套源码](/zh/docs/reference/patches/base/#components)

如果服务器和扩展已装好，可从[启动空实例](#cluster)开始。否则，以构建用户在 Linux shell 中执行以下命令，使用已准备好的可写源码目录和全新的安装前缀。把三处路径替换为实际目录。先准备上述开发依赖、GNU make、C/C++17 工具链、Bison、Flex，并将 ANTLR runtime 安装在 /usr/local。两项源码树检查成功时没有输出。完成后，安装前缀中应有服务器、PGXS 和扩展文件。确保服务器操作系统账号可以访问该前缀及运行库。

```sh
set -eu
export PG_SRC=/path/to/mimus BBF_SRC=/path/to/babelfish_extensions
prefix=/path/to/empty/install
git -C "$PG_SRC" diff --quiet
test "$(git -C "$PG_SRC" write-tree)" = 07fbb73680de442e5ed2f7e1b120de21914807b0
git -C "$BBF_SRC" diff --quiet
test "$(git -C "$BBF_SRC" write-tree)" = 891436a7f948d750956839fb5c12b77e82c0bfd1

(cd "$PG_SRC" && ./configure --prefix="$prefix" --with-icu --with-ssl=openssl \
    --with-libxml --with-uuid=e2fs && make -j4 && make install)
make -C "$PG_SRC/contrib/uuid-ossp" install

export PG_CONFIG="$prefix/bin/pg_config" USE_PGXS=1 cmake=cmake
export PATH="$prefix/bin:$PATH"
export CPLUS_INCLUDE_PATH="/usr/local/include/antlr4-runtime${CPLUS_INCLUDE_PATH:+:$CPLUS_INCLUDE_PATH}"
tsql_src="$BBF_SRC/contrib/babelfishpg_tsql"
make -C "$tsql_src" src/pltsql_node/pltsql_nodetags.h src/pl_gram.h
make -C "$tsql_src" -j4 antlr/libantlr_tsql.a
for module in money common tds tsql; do
    make -C "$BBF_SRC/contrib/babelfishpg_$module" -j4
    make -C "$BBF_SRC/contrib/babelfishpg_$module" install
done
```
