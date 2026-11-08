---
title: "Authentication"
description: "caching_sha2_password over TLS or RSA, mysql_clear_password, and how both use the PostgreSQL verifier."
weight: 20
icon: fa-solid fa-key
---

OpenHalo 18 authenticates MySQL connections against PostgreSQL's `pg_hba.conf` rules and the role verifiers stored in `pg_authid`. A single password set with `CREATE ROLE ... PASSWORD`, `ALTER ROLE ... PASSWORD`, or MySQL's `CREATE USER ... IDENTIFIED BY` / `ALTER USER` works on both port 5432 and port 3306.

## Supported authentication plugins {#plugins}

`aux_mysql` announces `mysql.default_authentication_plugin` in the initial handshake packet (`caching_sha2_password` by default):

| Plugin | Wire exchange | When to use |
| --- | --- | --- |
| `caching_sha2_password` | 20-byte random scramble in handshake; fast path uses shared-memory `SHA256(SHA256(pw))` cache; full path sends the password over TLS or encrypted with the server's RSA public key (RSA-OAEP) | Default for MySQL 8.0+ and modern 5.7/8.x drivers (Connector/J, `go-sql-driver`, `PyMySQL`, `mysql` / MariaDB CLI). Requires OpenSSL for TLS or RSA full authentication. |
| `mysql_clear_password` | Client sends the cleartext password packet (`\0`-terminated); server validates it against `pg_authid` | Legacy clients that cannot perform `caching_sha2_password` RSA exchange, or builds compiled without `--with-openssl`. Use over TLS or local loopback. |
{.fields}

Unlike openHalo 1.0, which used `mysql_native_password`, OpenHalo 18 defaults to `caching_sha2_password` because PostgreSQL stores `SCRAM-SHA-256` or `MD5` verifiers in `pg_authid.rolpassword`, from which a `SHA1(SHA1(password))` or `SHA256(SHA256(password))` digest cannot be derived without seeing the plaintext password once.

## How `caching_sha2_password` works {#caching-sha2}

`caching_sha2_password` follows the same two-path state machine as MySQL 8:

1. **Fast authentication path (`0x03` Perform Fast Authentication)**:
   - In the initial handshake response, the client sends `XOR(SHA256(pw), SHA256(SHA256(SHA256(pw)) || nonce))`.
   - The server looks up the role in its shared-memory cache (`mysql.auth_cache_size`, default `1024` entries). Each entry stores the `stage2` digest `SHA256(SHA256(pw))` and a `SHA256` digest of the role's current `pg_authid.rolpassword`.
   - If an entry exists and its `rolpassword` digest still matches `pg_authid`, the server verifies the scramble in constant time and sends `AuthMoreData(0x03)` followed by `OK`.
2. **Full authentication path (`0x04` Perform Full Authentication)**:
   - On the first login of a user after server start (or after `ALTER ROLE ... PASSWORD` changes `pg_authid.rolpassword`, or when `mysql.auth_cache_size = 0`), the cache misses and the server sends `AuthMoreData(0x04)`.
   - **Over TLS**: if the client negotiated TLS in the handshake capability flags, the client sends the password in cleartext over the encrypted TLS stream.
   - **Over unencrypted TCP (RSA-OAEP)**: the client sends `0x02` to request the server's RSA public key. The server replies with the PEM public key derived from `mysql.rsa_private_key_file` (default `$PGDATA/mysql_rsa_private_key.pem`, auto-generated on first start). The client XORs the password with the 20-byte handshake nonce, encrypts it with RSA-OAEP, and sends the ciphertext.
   - The server decrypts the password, validates it against the role's PostgreSQL `SCRAM-SHA-256` or `MD5` verifier in `pg_authid`, and—on success—stores `SHA256(SHA256(pw))` and `SHA256(rolpassword)` in the shared-memory cache for subsequent fast logins.

> [!NOTE]
> Because every cache entry records `SHA256(pg_authid.rolpassword)`, changing a user's password from either PostgreSQL (`ALTER ROLE ... PASSWORD`) or MySQL (`ALTER USER ... IDENTIFIED BY`) immediately invalidates the cached `stage2` digest without requiring `FLUSH PRIVILEGES` or a cache hook.

## Interaction with `pg_hba.conf` and TLS {#hba-tls}

`aux_mysql` runs authentication in the kernel hook's `authenticate` callback after reading `pg_hba.conf`:

- **`trust`**, **`reject`**, and **`scram-sha-256` / `md5` / `password`** rules in `pg_hba.conf` are enforced for MySQL connections using the client's IP address, target database (`mysql.database`) and username.
- **`hostssl`** rules require the MySQL client to upgrade the connection to TLS during the handshake before sending credentials.
- TLS on port 3306 reuses PostgreSQL's `secure_open_server()` and `ssl_cert_file` / `ssl_key_file` / `ssl_ca_file` settings. Active TLS connections appear in `pg_stat_ssl`.
