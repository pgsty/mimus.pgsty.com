---
title: "构建与安装"
description: "构建依赖、configure 选项、RPM 打包与远程登录配置。"
weight: 10
icon: fa-solid fa-download
---

OpenHalo 18 目前以源码形式公开在 [pgsty/openhalo](https://github.com/pgsty/openhalo)（tag `v18.6`，提交 `60e7a225`），尚未发布预编译二进制包。

## 构建依赖与 configure 选项 {#build}

在 Enterprise Linux 9 上安装 C 编译工具链、解析器生成工具、ICU、OpenSSL 以及 MySQL 客户端：

```bash
sudo dnf install -y git gcc make bison flex perl \
  readline-devel zlib-devel libicu-devel openssl-devel mariadb
```

| 依赖包 | 要求 | 用途 |
| --- | --- | --- |
| `libicu-devel` | 必需 | `aux_mysql` 使用 ICU 非确定性排序规则（`mysql.case_insensitive`）实现 MySQL 默认的大小写不敏感比较。 |
| `openssl-devel` | 推荐（`--with-openssl`） | 为 3306 端口提供 TLS 支持，并为 `caching_sha2_password` 提供 RSA-OAEP 公钥交换。未启用 OpenSSL 时，MySQL 密码登录只能使用 `mysql_clear_password`。 |
| `bison`、`flex`、`perl` | 必需 | 编译 PostgreSQL 解析器以及 `contrib/aux_mysql/src/parser/mys_gram.y`。 |
{.fields}

OpenHalo 18 支持三种 GNU `make` 构建方式：

1. **源码树内构建**（同时编译 PostgreSQL 18.6 与 `contrib/aux_mysql`）：

   ```bash
   ./configure --prefix=/usr/local/pgsql --with-openssl
   make -j"$(nproc)"
   sudo make install
   ```

2. **VPATH（树外）构建**：

   ```bash
   mkdir build && cd build
   ../configure --prefix=/usr/local/pgsql --with-openssl
   make -j"$(nproc)"
   sudo make install
   ```

3. **针对已安装内核单独用 PGXS 构建 `aux_mysql`**（目标 PostgreSQL 18 需已打上协议钩子补丁）：

   ```bash
   make -C contrib/aux_mysql PG_CONFIG=/usr/local/pgsql/bin/pg_config
   sudo make -C contrib/aux_mysql PG_CONFIG=/usr/local/pgsql/bin/pg_config install
   ```

> [!WARNING]
> 不要使用 Meson 构建 `v18.6`。`contrib/meson.build` 未纳入 `aux_mysql`，而默认 `postgresql.conf.sample` 会无条件预加载 `aux_mysql`，导致 `initdb` 在启动时报 `FATAL: could not access file "aux_mysql"`（`F14`）。本地提交 `9dc937f`（未推送）已在 Meson 配置阶段直接报错拦截。

## RPM 打包布局 {#rpm}

在 2026-11-07 审查中验证过的 RPM 打包配方（`openhalodb-18`，配方提交 `30b2fe35`，平台为 Enterprise Linux 9 aarch64）采用以下隔离布局：

- **安装前缀**：`/usr/halo-18`（可执行文件位于 `/usr/halo-18/bin`，动态库与 `aux_mysql.so` 位于 `/usr/halo-18/lib`，扩展 SQL 脚本位于 `/usr/halo-18/share/extension`）。
- **依赖库隔离**：ELF `RUNPATH` 仅保留 `/usr/halo-18/lib`，且包内私有的 `libpq.so` 等库不向系统 RPM 声明 `Provides` / `Requires`。因此 OpenHalo 18（`/usr/halo-18`）可以与 openHalo 1.0（`/usr/halo-14`）在同一台机器上并存，并使用不同端口同时运行。
- **当前范围限制**：该 spec 显式指定了 `--without-llvm`，且目前仅在 EL9 aarch64 上完成了构建与安装验证（`V01`）。

## 实例初始化与扩展创建 {#setup}

以操作系统用户 `postgres` 初始化数据目录并启动实例：

```bash
sudo -iu postgres /usr/local/pgsql/bin/initdb -D /var/lib/openhalo/data
sudo -iu postgres /usr/local/pgsql/bin/pg_ctl -D /var/lib/openhalo/data -l /var/lib/openhalo/server.log start
```

`initdb` 会在生成的 `postgresql.conf` 末尾写入五项默认配置：

```ini
unix_socket_directories = '/tmp'
shared_preload_libraries = 'aux_mysql'
mysql.listener_on = true
mysql.port = 3306
mysql.halo_mysql_version = '5.7.32-log'
```

当 `mysql.auto_create_extension = on`（默认）时：

- **在 `v18.6`（`60e7a225`）中**：实例完成恢复后会启动 `aux_mysql setup` 后台进程连接 `mysql.database`（默认 `postgres`）并执行 `CREATE EXTENSION IF NOT EXISTS aux_mysql`。在 `v18.6` 上向 `mysql.database` 执行 `pg_dump` / `pg_restore` 全量恢复前，请先将 `mysql.auto_create_extension` 设为 `off` 并重启，避免后台进程与恢复任务争抢创建扩展（`F04a`）。
- **在本地提交 `9dc937f`（未推送）中**：移除了后台进程，改为在首个已认证超级用户通过 MySQL 协议连入时同步完成安装。若普通 MySQL 用户会在超级用户之前连入，需先在 `mysql.database` 中手工执行 `CREATE EXTENSION aux_mysql;`。

若需将 `aux_mysql` 与其他需要预加载的扩展（如 `pg_tde` 或 `pg_stat_statements`）叠加使用，请将它们合并写在同一个逗号分隔的 `shared_preload_libraries` 配置项中，不要追加第二行 `shared_preload_libraries`（后写的行会覆盖前一行）。

## 远程访问与配置迁移 {#remote-upgrade}

开启远程 MySQL 连接的步骤：

1. 在 `postgresql.conf` 中设置 `listen_addresses = '*'`（或单独设置 `mysql.listen_addresses`）。
2. 在 `pg_hba.conf` 中添加客户端网段的 `scram-sha-256`、`md5` 或强制 TLS 的 `hostssl` 规则。
3. 执行 `pg_ctl -D /var/lib/openhalo/data restart`。修改监听地址必须完整重启实例，仅执行 `reload` 不会重新绑定端口。

从 openHalo 1.0（PostgreSQL 14）迁移时的注意事项：

- **不支持 `pg_upgrade` 物理升级**：不支持对 openHalo 1.0 数据目录直接运行 `pg_upgrade`（`N05`），需采用逻辑导出与恢复。
- **清理旧配置项**：从 `postgresql.conf` 中删去 `database_compat_mode = 'mysql'`（否则会导致 OpenHalo 18 启动报错退出）和已废弃的 `mysql.ci_collation`。
- **转换不兼容列类型**：导出恢复前，将 `ENUM` 与 `SET` 列改写为带 `CHECK` 约束的 `TEXT` 列（`F10`），将负值或超过 `24:00:00` 的 `TIME` 列改写为 `INTERVAL` 列（`N02`）。
