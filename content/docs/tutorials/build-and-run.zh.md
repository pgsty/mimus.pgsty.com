---
title: 编译并启动首个 Mimus 实例
linkTitle: 编译与启动
description: 从公开 Git 源码树编译 Mimus 19.0.1 与 pg_mysql，初始化数据目录并验证原生 PostgreSQL 连接。
weight: 10
---

## 环境准备 {#prereqs}

准备一台安装有 PostgreSQL 标准编译依赖的 Linux 主机（Debian 13、Ubuntu 24.04/26.04 或 Rocky Linux 9/10），包括 C11 编译器（`gcc` 或 `clang`）、`meson` / `ninja` 或 GNU `make`、`bison`、`flex`、`libreadline-dev`、`zlib1g-dev`、`libssl-dev`、`libicu-dev`、`libxml2-dev` 与 `pkg-config`。

## 编译内核与 pg_mysql {#build}

克隆公开的 [pgsty/mimus](https://github.com/pgsty/mimus) 内核仓库与 [pgsty/pg_mysql](https://github.com/pgsty/pg_mysql) 扩展仓库，检出通过 `19.0.1-r4` 验收的提交，并安装到 `/usr/mimus-19`：

```sh
git clone https://github.com/pgsty/mimus.git
cd mimus && git checkout 0d8a551aa121

./configure --prefix=/usr/mimus-19 --with-ssl=openssl --with-icu --with-libxml
make -j"$(nproc)"
sudo make install
cd ..

git clone https://github.com/pgsty/pg_mysql.git
cd pg_mysql && git checkout 1e631f9802c5
make -j"$(nproc)" PG_CONFIG=/usr/mimus-19/bin/pg_config
sudo make PG_CONFIG=/usr/mimus-19/bin/pg_config install
```

> [!TIP] 编译更多扩展
> 如需在同一 `/usr/mimus-19` 前缀下安装 `pg_tde`、`spock` 或 `Babelfish`，请按[内核补丁清单](/zh/docs/reference/patches/base/#components)列出的配套源码提交，使用 `/usr/mimus-19/bin/pg_config` 编译安装。

## 初始化并核验实例 {#verify}

创建全新的数据目录，在 `5432` 端口启动服务，并检查内核版本与集群特性记录：

```sh
export PATH="/usr/mimus-19/bin:$PATH"
initdb -D /var/lib/mimus/data --auth-local=peer --auth-host=scram-sha-256 --encoding=UTF8
pg_ctl -D /var/lib/mimus/data -l /var/lib/mimus/logfile start

psql -X -d postgres -c "SELECT current_database(), current_user, version();"
psql -X -d postgres -c "SHOW mimus_required_features;"
```

在启用可选兼容协议或透明加密之前，新建集群的 `mimus_required_features` 为空，表示该目录仍保持标准社区 PostgreSQL 19.0 数据目录格式。

下一步可继续阅读[用 MySQL 写入，用 PostgreSQL 读取](/zh/docs/tutorials/shared-table/)，在该实例上开启 MySQL 线缆协议监听。
