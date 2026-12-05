---
title: "聚合支持函数"
description: "聚合执行时调用的内部状态转移函数和最终函数。"
weight: 140
---

聚合执行时调用的内部状态转移函数和最终函数。

## B {#b}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-bit-and-varbit-bigint-bit-varying-38684a38" href="#mysql-bit-and-varbit-bigint-bit-varying-38684a38">`mysql.bit_and_varbit(bigint, bit varying) → bigint`</a> | 将本行输入合并到聚合状态。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L105-L120) |
| <a id="mysql-bit-and-varbit-final-bigint-72ac3ad5" href="#mysql-bit-and-varbit-final-bigint-72ac3ad5">`mysql.bit_and_varbit_final(bigint) → bigint`</a> | 根据聚合状态生成结果。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L122-L130) |
| <a id="mysql-bit-or-varbit-bigint-bit-varying-95752274" href="#mysql-bit-or-varbit-bigint-bit-varying-95752274">`mysql.bit_or_varbit(bigint, bit varying) → bigint`</a> | 将本行输入合并到聚合状态。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L72-L87) |
| <a id="mysql-bit-or-varbit-final-bigint-0d0a24cc" href="#mysql-bit-or-varbit-final-bigint-0d0a24cc">`mysql.bit_or_varbit_final(bigint) → bigint`</a> | 根据聚合状态生成结果。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L89-L97) |
| <a id="mysql-bit-xor-varbit-bigint-bit-varying-a78769a2" href="#mysql-bit-xor-varbit-bigint-bit-varying-a78769a2">`mysql.bit_xor_varbit(bigint, bit varying) → bigint`</a> | 将本行输入合并到聚合状态。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L138-L153) |
| <a id="mysql-bit-xor-varbit-final-bigint-a9799302" href="#mysql-bit-xor-varbit-final-bigint-a9799302">`mysql.bit_xor_varbit_final(bigint) → bigint`</a> | 根据聚合状态生成结果。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L155-L163) |

## D {#d}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-dummy-min-finalfunc-for-bytea-pg-catalog-bytea-953c05ba" href="#mysql-dummy-min-finalfunc-for-bytea-pg-catalog-bytea-953c05ba">`mysql.dummy_min_finalfunc_for_bytea(bytea) → bytea`</a> | 根据聚合状态生成结果。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L20-L27) |
| <a id="mysql-dummy-min-sfunc-for-bytea-pg-catalog-bytea-pg-catalog-bytea-e8ad0aae" href="#mysql-dummy-min-sfunc-for-bytea-pg-catalog-bytea-pg-catalog-bytea-e8ad0aae">`mysql.dummy_min_sfunc_for_bytea(bytea, bytea) → bytea`</a> | 将本行输入合并到聚合状态。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L11-L18) |

## S {#s}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-sum-bool-bigint-boolean-2e843309" href="#mysql-sum-bool-bigint-boolean-2e843309">`mysql.sum_bool(bigint, boolean) → bigint`</a> | 将本行输入合并到聚合状态。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L171-L187) |
| <a id="mysql-sum-text-numeric-pg-catalog-text-7478a6e9" href="#mysql-sum-text-numeric-pg-catalog-text-7478a6e9">`mysql.sum_text(numeric, text) → numeric`</a> | 将本行输入合并到聚合状态。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L35-L54) |
| <a id="mysql-sum-text-final-numeric-2ea1556c" href="#mysql-sum-text-final-numeric-2ea1556c">`mysql.sum_text_final(numeric) → numeric`</a> | 根据聚合状态生成结果。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L56-L64) |

## T {#t}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-text-avg-accum-pg-catalog-internal-pg-catalog-text-f076e08b" href="#mysql-text-avg-accum-pg-catalog-internal-pg-catalog-text-f076e08b">`mysql.text_avg_accum(internal, text) → internal`</a> | 将本行输入合并到聚合状态。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L194-L197) · [C](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/src/mysm/aggregates.c#L21-L42) |
