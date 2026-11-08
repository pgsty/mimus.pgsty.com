---
title: "Testing"
description: "PostgreSQL regression with aux_mysql preloaded, the MySQL suite, drivers, sysbench and extension checks."
weight: 20
icon: fa-solid fa-vial
---

OpenHalo 18 includes both the upstream PostgreSQL regression suites (which run with `aux_mysql` preloaded by default) and the MySQL protocol test suite under `contrib/aux_mysql/tests/`.

## PostgreSQL regression and isolation suites {#pg-regress}

From the root of the built source tree, run the standard PostgreSQL regression and isolation suites:

```bash
# Core SQL regression suite (231 tests on PG 18.6)
make check EXTRA_REGRESS_OPTS="--temp-config=/path/to/no-mysql-port.conf"

# Isolation suite (122 tests on PG 18.6)
make -C src/test/isolation check
```

Because `postgresql.conf.sample` enables `shared_preload_libraries = 'aux_mysql'` and `mysql.port = 3306` by default, pass a temporary configuration file containing `mysql.port = 0` when running multiple temporary test clusters on the same host so they do not compete for port 3306.

## Provisioning a MySQL test instance {#instance}

The helper script `contrib/aux_mysql/tests/kernel_instance.sh` initializes an instance, configures `aux_mysql`, creates the test user `dbuser_mysql`, and creates the `test` schema inside `postgres`:

```bash
contrib/aux_mysql/tests/kernel_instance.sh <prefix> <pgdata> <pgport> <mysqlport>
```

For example:

```bash
contrib/aux_mysql/tests/kernel_instance.sh /usr/local/pgsql /tmp/oh18-data 5432 3306
```

## Running the bundled MySQL test suite {#mysql-suite}

Run `contrib/aux_mysql/tests/run.sh` against the running instance:

```bash
PGBIN=/usr/local/pgsql/bin PGPORT=5432 MYSQL_PORT=3306 \
  contrib/aux_mysql/tests/run.sh
```

`run.sh` executes five test stages:

1. **Smoke SQL scripts (`m1_pgsyntax.sql`–`m4_more.sql`)**: basic DDL, DML and PostgreSQL/MySQL syntax checks.
2. **Expected-output SQL scripts (`p*_*.sql` against `expected/*.out`)**: diffs output for transactions, collations, `AUTO_INCREMENT`, `SHOW` commands and ported upstream commits (`p5_upstream.sql`).
3. **PyMySQL application test (`app_pymysql.py`)**: tests connection setup, queries and parameter binding from Python.
4. **Raw binary protocol test (`stmt_raw.py`)**: exercises `COM_STMT_PREPARE`, `COM_STMT_EXECUTE`, `COM_STMT_SEND_LONG_DATA`, `COM_STMT_RESET` and `COM_STMT_CLOSE` at the packet level.
5. **CLI and driver checks**: tests `caching_sha2_password` over RSA, fast-auth cache, TLS (`--ssl`), wrong-password rejection (`ERROR 1045`), `mysqlslap` concurrency, and—when Go and Java toolchains and test binaries are present—the Go (`go-sql-driver/mysql`) and Java (Connector/J) driver suites.

> [!NOTE]
> In tag `v18.6` (`60e7a225`), `run.sh` prints error counts for `m1`–`m4` without failing the exit code, and skips the Go and Connector/J stages if their compiled test binaries are absent (`G01`). Local commit `9dc937f` (unpushed) updates `run.sh` to fail on unexpected `m1`–`m4` errors, rebuild the Go and Java test binaries from source, and return exit code `2` if required toolchains are missing.

## Running sysbench {#sysbench}

Run the OLTP workloads with `contrib/aux_mysql/tests/sysbench.sh`:

```bash
MYSQL_PORT=3306 contrib/aux_mysql/tests/sysbench.sh
```

The script runs `oltp_point_select`, `oltp_read_only`, `oltp_read_write` and `oltp_write_only`. Check both completion status and the count of `ignored errors` in the output: under concurrent writes (`oltp_read_write` and `oltp_write_only`), PostgreSQL MVCC and row locking produce deadlock/serialization retries where InnoDB waits on gap locks.

## Checking third-party PostgreSQL extensions {#ecosystem}

To verify that a third-party PostgreSQL extension loads and passes its smoke test alongside `aux_mysql`:

```bash
ECO_ROOT=/tmp/eco ECO_PRELOAD=aux_mysql \
  contrib/aux_mysql/tests/ecosystem/eco_check.sh <extension-name> <prefix> <pgport>
```

See [Status](/docs/mysql/status/) for the full verification matrix recorded on 2026-11-07.
