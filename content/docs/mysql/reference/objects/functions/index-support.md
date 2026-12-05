---
title: "Index support functions"
description: "Internal functions for index access, key comparison, hashing and operator-class registration."
weight: 150
---

Internal functions for index access, key comparison, hashing and operator-class registration.

## B {#b}

| Signature | Purpose | Source definition |
|---|---|---|
| <a id="mysql-binary-n-cmp-mysql-binary-n-mysql-binary-n-33532b06" href="#mysql-binary-n-cmp-mysql-binary-n-mysql-binary-n-33532b06">`mysql.binary_n_cmp(mysql.binary_n, mysql.binary_n) → integer`</a> | Compare binary keys in B-tree order. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L512-L513) |
| <a id="mysql-binary-n-cmp-bytea-mysql-binary-n-pg-catalog-bytea-6cc0123c" href="#mysql-binary-n-cmp-bytea-mysql-binary-n-pg-catalog-bytea-6cc0123c">`mysql.binary_n_cmp_bytea(mysql.binary_n, bytea) → integer`</a> | Compare binary keys in B-tree order. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L530-L531) |
| <a id="mysql-binary-n-cmp-varbinary-n-mysql-binary-n-mysql-varbinary-n-a36d6294" href="#mysql-binary-n-cmp-varbinary-n-mysql-binary-n-mysql-varbinary-n-a36d6294">`mysql.binary_n_cmp_varbinary_n(mysql.binary_n, mysql.varbinary_n) → integer`</a> | Compare binary keys in B-tree order. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L530-L531) |
| <a id="mysql-binary-n-hash-mysql-binary-n-3085cb50" href="#mysql-binary-n-hash-mysql-binary-n-3085cb50">`mysql.binary_n_hash(mysql.binary_n) → integer`</a> | Hash the binary key for a hash index. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L572-L573) |
| <a id="mysql-binary-n-hash-extended-mysql-binary-n-bigint-06c3c24b" href="#mysql-binary-n-hash-extended-mysql-binary-n-bigint-06c3c24b">`mysql.binary_n_hash_extended(mysql.binary_n, bigint) → bigint`</a> | Hash the binary key for a hash index. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L574-L575) |
| <a id="mysql-bytea-cmp-binary-n-pg-catalog-bytea-mysql-binary-n-d92734c8" href="#mysql-bytea-cmp-binary-n-pg-catalog-bytea-mysql-binary-n-d92734c8">`mysql.bytea_cmp_binary_n(bytea, mysql.binary_n) → integer`</a> | Compare binary keys in B-tree order. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L530-L531) |
| <a id="mysql-bytea-cmp-varbinary-n-pg-catalog-bytea-mysql-varbinary-n-83d0e31b" href="#mysql-bytea-cmp-varbinary-n-pg-catalog-bytea-mysql-varbinary-n-83d0e31b">`mysql.bytea_cmp_varbinary_n(bytea, mysql.varbinary_n) → integer`</a> | Compare binary keys in B-tree order. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L530-L531) |

## H {#h}

| Signature | Purpose | Source definition |
|---|---|---|
| <a id="mysql-hexlit-cmp-mysql-hexlit-mysql-hexlit-2ac24ad4" href="#mysql-hexlit-cmp-mysql-hexlit-mysql-hexlit-2ac24ad4">`mysql.hexlit_cmp(mysql.hexlit, mysql.hexlit) → integer`</a> | Compare binary keys in B-tree order. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L140-L141) |
| <a id="mysql-hexlit-hash-mysql-hexlit-81101578" href="#mysql-hexlit-hash-mysql-hexlit-81101578">`mysql.hexlit_hash(mysql.hexlit) → integer`</a> | Hash the binary key for a hash index. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L142-L143) |
| <a id="mysql-hexlit-hash-extended-mysql-hexlit-bigint-35cb614d" href="#mysql-hexlit-hash-extended-mysql-hexlit-bigint-35cb614d">`mysql.hexlit_hash_extended(mysql.hexlit, bigint) → bigint`</a> | Hash the binary key for a hash index. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L144-L145) |

## P {#p}

| Signature | Purpose | Source definition |
|---|---|---|
| <a id="mysql-prefix-1042-cmp-character-character-e5d9e24e" href="#mysql-prefix-1042-cmp-character-character-e5d9e24e">`mysql.prefix_1042_cmp(character, character) → integer`</a> | Compare two keys for a mysql_prefix index. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L74-L76) · [C](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/src/mys_prefix.c#L811-L819) |
| <a id="mysql-prefix-17-cmp-pg-catalog-bytea-pg-catalog-bytea-c8605f4d" href="#mysql-prefix-17-cmp-pg-catalog-bytea-pg-catalog-bytea-c8605f4d">`mysql.prefix_17_cmp(bytea, bytea) → integer`</a> | Compare two keys for a mysql_prefix index. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L74-L76) · [C](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/src/mys_prefix.c#L811-L819) |
| <a id="mysql-prefix-25-cmp-pg-catalog-text-pg-catalog-text-838ef205" href="#mysql-prefix-25-cmp-pg-catalog-text-pg-catalog-text-838ef205">`mysql.prefix_25_cmp(text, text) → integer`</a> | Compare two keys for a mysql_prefix index. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L74-L76) · [C](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/src/mys_prefix.c#L811-L819) |
| <a id="mysql-prefix-53875699983efc79eeb9e023e66605f5-cmp-mysql-binary-n-mysql-binary-n-82bcd820" href="#mysql-prefix-53875699983efc79eeb9e023e66605f5-cmp-mysql-binary-n-mysql-binary-n-82bcd820">`mysql.prefix_53875699983efc79eeb9e023e66605f5_cmp(mysql.binary_n, mysql.binary_n) → integer`</a> | Compare two keys for a mysql_prefix index. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L74-L76) · [C](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/src/mys_prefix.c#L811-L819) |
| <a id="mysql-prefix-b8aba7e65857eaf6a91ca737fb14b87b-cmp-mysql-varbinary-n-mysql-varbinary-n-3a9af41e" href="#mysql-prefix-b8aba7e65857eaf6a91ca737fb14b87b-cmp-mysql-varbinary-n-mysql-varbinary-n-3a9af41e">`mysql.prefix_b8aba7e65857eaf6a91ca737fb14b87b_cmp(mysql.varbinary_n, mysql.varbinary_n) → integer`</a> | Compare two keys for a mysql_prefix index. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L74-L76) · [C](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/src/mys_prefix.c#L811-L819) |
| <a id="mysql-prefix-handler-pg-catalog-internal-d0bf55be" href="#mysql-prefix-handler-pg-catalog-internal-d0bf55be">`mysql.prefix_handler(internal) → index_am_handler`</a> | Supply the mysql_prefix access method callbacks. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L18-L19) · [C](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/src/mys_prefix.c#L1318-L1360) |
| <a id="mysql-prefix-options-pg-catalog-internal-161533fc" href="#mysql-prefix-options-pg-catalog-internal-161533fc">`mysql.prefix_options(internal) → void`</a> | Declare index operator-class options for prefix keys. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L21-L22) · [C](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/src/mys_prefix.c#L623-L631) |

## R {#r}

| Signature | Purpose | Source definition |
|---|---|---|
| <a id="mysql-register-prefix-binary-pg-catalog-regtype-c1224406" href="#mysql-register-prefix-binary-pg-catalog-regtype-c1224406">`mysql.register_prefix_binary(t regtype) → void`</a> | Register prefix-index support for a type. EXECUTE is restricted. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L106-L107) |
| <a id="mysql-register-prefix-type-pg-catalog-regtype-boolean-b9128038" href="#mysql-register-prefix-type-pg-catalog-regtype-boolean-b9128038">`mysql.register_prefix_type(t regtype, string_storage boolean) → void`</a> | Register prefix-index support for a type. EXECUTE is restricted. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L45-L92) |

## V {#v}

| Signature | Purpose | Source definition |
|---|---|---|
| <a id="mysql-varbinary-n-cmp-mysql-varbinary-n-mysql-varbinary-n-116f28c6" href="#mysql-varbinary-n-cmp-mysql-varbinary-n-mysql-varbinary-n-116f28c6">`mysql.varbinary_n_cmp(mysql.varbinary_n, mysql.varbinary_n) → integer`</a> | Compare binary keys in B-tree order. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L512-L513) |
| <a id="mysql-varbinary-n-cmp-binary-n-mysql-varbinary-n-mysql-binary-n-85540e5d" href="#mysql-varbinary-n-cmp-binary-n-mysql-varbinary-n-mysql-binary-n-85540e5d">`mysql.varbinary_n_cmp_binary_n(mysql.varbinary_n, mysql.binary_n) → integer`</a> | Compare binary keys in B-tree order. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L530-L531) |
| <a id="mysql-varbinary-n-cmp-bytea-mysql-varbinary-n-pg-catalog-bytea-2da8a0e2" href="#mysql-varbinary-n-cmp-bytea-mysql-varbinary-n-pg-catalog-bytea-2da8a0e2">`mysql.varbinary_n_cmp_bytea(mysql.varbinary_n, bytea) → integer`</a> | Compare binary keys in B-tree order. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L530-L531) |
| <a id="mysql-varbinary-n-hash-mysql-varbinary-n-d3c76180" href="#mysql-varbinary-n-hash-mysql-varbinary-n-d3c76180">`mysql.varbinary_n_hash(mysql.varbinary_n) → integer`</a> | Hash the binary key for a hash index. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L572-L573) |
| <a id="mysql-varbinary-n-hash-extended-mysql-varbinary-n-bigint-d1a9fc8a" href="#mysql-varbinary-n-hash-extended-mysql-varbinary-n-bigint-d1a9fc8a">`mysql.varbinary_n_hash_extended(mysql.varbinary_n, bigint) → bigint`</a> | Hash the binary key for a hash index. | [Generated definition](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L574-L575) |
