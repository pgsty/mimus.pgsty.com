---
title: "Build and install"
description: "Build dependencies, configure options, RPM packaging and remote login setup."
weight: 10
icon: fa-solid fa-download
---

OpenHalo 18 is published as source code at [pgsty/openhalo](https://github.com/pgsty/openhalo) (tag `v18.6`, commit `60e7a225`). No pre-built binary packages have been published yet.

## Build dependencies and configure options {#build}

On Enterprise Linux 9, install the C toolchain, parser generators, ICU, OpenSSL and a MySQL client:

```bash
sudo dnf install -y git gcc make bison flex perl \
  readline-devel zlib-devel libicu-devel openssl-devel mariadb
```

| Dependency | Requirement | Why it is needed |
| --- | --- | --- |
| `libicu-devel` | Required | `aux_mysql` creates ICU nondeterministic collations (`mysql.case_insensitive`) for MySQL's default case-insensitive comparisons. |
| `openssl-devel` | Recommended (`--with-openssl`) | Enables TLS on port 3306 and RSA-OAEP public-key exchange for `caching_sha2_password`. Without OpenSSL, MySQL password logins must use `mysql_clear_password`. |
| `bison`, `flex`, `perl` | Required | Compiles PostgreSQL's parser and `contrib/aux_mysql/src/parser/mys_gram.y`. |
{.fields}

OpenHalo 18 supports three GNU `make` build modes:

1. **In-tree build** (builds PostgreSQL 18.6 and `contrib/aux_mysql` together):

   ```bash
   ./configure --prefix=/usr/local/pgsql --with-openssl
   make -j"$(nproc)"
   sudo make install
   ```

2. **VPATH (out-of-tree) build**:

   ```bash
   mkdir build && cd build
   ../configure --prefix=/usr/local/pgsql --with-openssl
   make -j"$(nproc)"
   sudo make install
   ```

3. **Standalone PGXS build of `aux_mysql`** (against an installed PostgreSQL 18 tree that includes the protocol hook patch):

   ```bash
   make -C contrib/aux_mysql PG_CONFIG=/usr/local/pgsql/bin/pg_config
   sudo make -C contrib/aux_mysql PG_CONFIG=/usr/local/pgsql/bin/pg_config install
   ```

> [!WARNING]
> Do not build tag `v18.6` with Meson. `contrib/meson.build` does not include `aux_mysql`, whereas `postgresql.conf.sample` preloads `aux_mysql` by default, causing `initdb` to fail with `FATAL: could not access file "aux_mysql"` (`F14`). Local commit `9dc937f` (unpushed) rejects Meson at configure time.

## RPM packaging layout {#rpm}

An RPM build recipe (`openhalodb-18`, evaluated at recipe commit `30b2fe35` on Enterprise Linux 9 aarch64 during the 2026-11-07 review) packages OpenHalo 18 with the following layout:

- **Install prefix**: `/usr/halo-18` (binaries in `/usr/halo-18/bin`, libraries and `aux_mysql.so` in `/usr/halo-18/lib`, extension SQL files in `/usr/halo-18/share/extension`).
- **Library isolation**: ELF `RUNPATH` is restricted to `/usr/halo-18/lib`, and private libraries (`libpq.so`) are excluded from RPM `Provides` and `Requires`. This allows OpenHalo 18 (`/usr/halo-18`) and openHalo 1.0 (`/usr/halo-14`) to be installed and run side by side on the same machine on different ports.
- **Current recipe limits**: the spec passes `--without-llvm` and has only been verified on EL9 aarch64 (`V01`).

## Instance initialization and extension creation {#setup}

Initialize and start a cluster as the `postgres` operating system user:

```bash
sudo -iu postgres /usr/local/pgsql/bin/initdb -D /var/lib/openhalo/data
sudo -iu postgres /usr/local/pgsql/bin/pg_ctl -D /var/lib/openhalo/data -l /var/lib/openhalo/server.log start
```

`initdb` writes five OpenHalo defaults at the end of `postgresql.conf`:

```ini
unix_socket_directories = '/tmp'
shared_preload_libraries = 'aux_mysql'
mysql.listener_on = true
mysql.port = 3306
mysql.halo_mysql_version = '5.7.32-log'
```

When `mysql.auto_create_extension = on` (the default):

- **In `v18.6` (`60e7a225`)**: the `aux_mysql setup` background worker connects to `mysql.database` (default `postgres`) after recovery and runs `CREATE EXTENSION IF NOT EXISTS aux_mysql`. Before running a full `pg_dump` / `pg_restore` into `mysql.database` on `v18.6`, set `mysql.auto_create_extension = off` and restart so the background worker does not race with the restore (`F04a`).
- **In local commit `9dc937f` (unpushed)**: the background worker is removed; `aux_mysql` is installed synchronously on the first authenticated superuser connection over the MySQL protocol. If ordinary MySQL users connect before a superuser has connected, run `CREATE EXTENSION aux_mysql;` in `mysql.database` first.

When stacking `aux_mysql` with other preloaded extensions (such as `pg_tde` or `pg_stat_statements`), combine them into a single comma-separated `shared_preload_libraries` line rather than adding a second `shared_preload_libraries` assignment, which would overwrite the first.

## Remote access and configuration migration {#remote-upgrade}

To accept remote MySQL connections:

1. Set `listen_addresses = '*'` (or set `mysql.listen_addresses` specifically for the MySQL port) in `postgresql.conf`.
2. Add a host authentication rule (`scram-sha-256` or `md5`, or `hostssl` to require TLS) in `pg_hba.conf`.
3. Run `pg_ctl -D /var/lib/openhalo/data restart`. Changing `listen_addresses` or `mysql.listen_addresses` requires a full server restart, not a reload.

When migrating from openHalo 1.0 (PostgreSQL 14):

- **No physical `pg_upgrade`**: running `pg_upgrade` against an openHalo 1.0 data directory is unsupported (`N05`). Use logical dump and restore.
- **Clean up `postgresql.conf`**: remove `database_compat_mode = 'mysql'` (which causes a startup `FATAL` in OpenHalo 18) and `mysql.ci_collation` (obsolete).
- **Check unsupported 1.0 column types**: convert `ENUM` and `SET` columns to `TEXT` with `CHECK` constraints (`F10`), and convert negative or `> 24:00:00` `TIME` columns to `INTERVAL` (`N02`) before restoring into OpenHalo 18.
