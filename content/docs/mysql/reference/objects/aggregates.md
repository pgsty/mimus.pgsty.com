---
title: "Aggregates"
description: "SQL aggregates, their input types and the result produced for a group."
weight: 60
---

SQL aggregates, their input types and the result produced for a group.

| Signature | Purpose | Source definition |
|---|---|---|
| <a id="mysql-avg-pg-catalog-text-90a76362" href="#mysql-avg-pg-catalog-text-90a76362">`mysql.avg(text) → numeric`</a> | Average numeric values read from text. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L199-L203) |
| <a id="mysql-bit-and-bit-varying-bd3ce1ac" href="#mysql-bit-and-bit-varying-bd3ce1ac">`mysql.bit_and(bit varying) → bigint`</a> | Combine inputs with bitwise AND. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L132-L136) |
| <a id="mysql-bit-or-bit-varying-6171cd01" href="#mysql-bit-or-bit-varying-6171cd01">`mysql.bit_or(bit varying) → bigint`</a> | Combine inputs with bitwise OR. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L99-L103) |
| <a id="mysql-bit-xor-bit-varying-f8825c13" href="#mysql-bit-xor-bit-varying-f8825c13">`mysql.bit_xor(bit varying) → bigint`</a> | Combine inputs with bitwise XOR. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L165-L169) |
| <a id="mysql-dummy-min-for-bytea-pg-catalog-bytea-7ef5b6eb" href="#mysql-dummy-min-for-bytea-pg-catalog-bytea-7ef5b6eb">`mysql.dummy_min_for_bytea(bytea) → bytea`</a> | Internal aggregate that retains the input passed to its transition function. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L29-L33) |
| <a id="mysql-sum-boolean-8dff47c0" href="#mysql-sum-boolean-8dff47c0">`mysql.sum(boolean) → bigint`</a> | Sum the converted inputs. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L189-L192) |
| <a id="mysql-sum-pg-catalog-text-cfcd2a7f" href="#mysql-sum-pg-catalog-text-cfcd2a7f">`mysql.sum(text) → numeric`</a> | Sum the converted inputs. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L66-L70) |
