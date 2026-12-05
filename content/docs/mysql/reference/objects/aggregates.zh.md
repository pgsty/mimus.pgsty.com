---
title: "聚合"
description: "按输入类型查找聚合，核对每组结果的返回类型。"
weight: 60
---

按输入类型查找聚合，核对每组结果的返回类型。

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-avg-pg-catalog-text-90a76362" href="#mysql-avg-pg-catalog-text-90a76362">`mysql.avg(text) → numeric`</a> | 对从文本读取的数值求平均。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L199-L203) |
| <a id="mysql-bit-and-bit-varying-bd3ce1ac" href="#mysql-bit-and-bit-varying-bd3ce1ac">`mysql.bit_and(bit varying) → bigint`</a> | 对各行输入做按位与。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L132-L136) |
| <a id="mysql-bit-or-bit-varying-6171cd01" href="#mysql-bit-or-bit-varying-6171cd01">`mysql.bit_or(bit varying) → bigint`</a> | 对各行输入做按位或。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L99-L103) |
| <a id="mysql-bit-xor-bit-varying-f8825c13" href="#mysql-bit-xor-bit-varying-f8825c13">`mysql.bit_xor(bit varying) → bigint`</a> | 对各行输入做按位异或。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L165-L169) |
| <a id="mysql-dummy-min-for-bytea-pg-catalog-bytea-7ef5b6eb" href="#mysql-dummy-min-for-bytea-pg-catalog-bytea-7ef5b6eb">`mysql.dummy_min_for_bytea(bytea) → bytea`</a> | 内部聚合，保留传给转移函数的输入值。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L29-L33) |
| <a id="mysql-sum-boolean-8dff47c0" href="#mysql-sum-boolean-8dff47c0">`mysql.sum(boolean) → bigint`</a> | 累加转换后的输入值。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L189-L192) |
| <a id="mysql-sum-pg-catalog-text-cfcd2a7f" href="#mysql-sum-pg-catalog-text-cfcd2a7f">`mysql.sum(text) → numeric`</a> | 累加转换后的输入值。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/45-func-agg.sql#L66-L70) |
