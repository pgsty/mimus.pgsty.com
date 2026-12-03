---
title: "Install and connect"
description: "Install the matching pg_mysql, enable its listener and write a row as an application user."
weight: 10
---

This walkthrough uses a fresh Linux instance, a local PostgreSQL administrator and a MariaDB `mysql` client. Install the OpenSSL command-line tool for the certificate step. Both ports must be free. At the end, the application owns one schema and can create and read its own tables. The TLS certificate below is for this loopback example.

## Install the matching server and extension {#build}

Use the 19.0.1 source workspace containing `mimus/`, `pg_mysql/` and `patch/19.0.1/`. The recipe uses the full kernel commit and the extension parent plus its release diff. The 19.0.1 manifest identifies source inputs and supplies no RPM or DEB package names. A binary package repository for this combination is unverified. Build with a C toolchain, GNU make, Git, Bison, Flex, Perl (including FindBin), pkg-config and development headers for ICU, OpenSSL, readline and zlib. Run the following from the workspace root as a build user. The example installs under a new writable prefix. If you already have this exact kernel installed, set `PREFIX` to its prefix and build just the paired extension.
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

Expect `PostgreSQL 19.0` and the installed control file. The version number alone cannot identify the patched server. Both builds must use the same prefix, readable and executable by the server account. A system administrator can provision the example prefix for the build user. [Kernel and source identities](/docs/mysql/architecture/)

## Initialize, preload and restart {#init}

In a shell running as OS user `postgres`, choose an unused data directory. The native socket uses peer authentication and the TCP loopback entries use SCRAM. Start PostgreSQL once, then enable the second listener. On an existing service, preserve its other preload entries and use its usual restart command.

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

Expect `pg_mysql`. SQL installation is per PostgreSQL database. Preloading is cluster-wide and takes effect at restart.

## Prepare the database and role in psql {#setup}

From the same shell, run `psql -X -v ON_ERROR_STOP=1 -d postgres`. As the database superuser, enter the following. At the password prompt, choose a password for the new role. The fresh database grants `CONNECT` to `PUBLIC`; if you revoked it, grant `CONNECT ON DATABASE postgres` to `app_user`.

```sql
CREATE EXTENSION pg_mysql;
SELECT extversion FROM pg_extension WHERE extname = 'pg_mysql';
CREATE ROLE app_user LOGIN;
\password app_user
CREATE SCHEMA app AUTHORIZATION app_user;
\q
```

Expect extension version `1.0`. Schema ownership gives `app_user` the rights required by this example.

## Write with mysql and read with psql {#query}

In the same OS shell, connect over TCP as the **ordinary database role**. Supply the password just set. If the client runs under another OS account, give it a readable copy of the public certificate and adjust the CA path.

```bash
mysql --protocol=TCP -h 127.0.0.1 -P 3306 -u app_user -p \
  --ssl-ca="$PGDATA/server.crt" --ssl-verify-server-cert app
```

At the `mysql` prompt, run these statements in schema `app`.

```sql
SELECT DATABASE(), @@version, @@version_comment;
SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid();
CREATE TABLE notes (id INT PRIMARY KEY AUTO_INCREMENT, body VARCHAR(40) NOT NULL);
INSERT INTO notes (body) VALUES ('hello');
SELECT id, body FROM notes ORDER BY id;
```

The verified MariaDB 10.11.19 client returned `app`, `5.7.32-log`, `OpenHalo 19.0.0 (PostgreSQL 19.0)`, then `1` for TLS. The last query returned one row, `1 | hello`. Type `exit`, then cross-check on the native port as the database administrator.

```bash
psql -XAt -d postgres -c 'SELECT id, body FROM app.notes ORDER BY id'
# 1|hello
```

## Connect from another host {#remote}

Configure the intended interface, HBA rule, trusted CA and server identity before opening the listener to the application. Oracle MySQL and MariaDB use different TLS option names. [Authentication and TLS](/docs/mysql/reference/authentication/#hba-tls)
{#remote-upgrade}
