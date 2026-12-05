---
title: "数值函数"
description: "用于取整、除法、进制转换和其他数值计算。"
weight: 20
---

用于取整、除法、进制转换和其他数值计算。

## bit_count {#bit_count}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-bit-count-bigint-ed1c76a0" href="#mysql-bit-count-bigint-ed1c76a0">`mysql.bit_count(bigint) → integer`</a> | 统计置为 1 的位数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L692-L703) |
| <a id="mysql-bit-count-pg-catalog-bytea-91fc6cb3" href="#mysql-bit-count-pg-catalog-bytea-91fc6cb3">`mysql.bit_count(bytea) → integer`</a> | 统计置为 1 的位数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L705-L713) |
| <a id="mysql-bit-count-pg-catalog-text-1baf38fe" href="#mysql-bit-count-pg-catalog-text-1baf38fe">`mysql.bit_count(text) → integer`</a> | 统计置为 1 的位数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L681-L690) |

## ceil {#ceil}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-ceil-pg-catalog-text-130221b7" href="#mysql-ceil-pg-catalog-text-130221b7">`mysql.ceil(text) → bigint`</a> | 向上取整。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L107-L120) |

## ceiling {#ceiling}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-ceiling-pg-catalog-text-34daef38" href="#mysql-ceiling-pg-catalog-text-34daef38">`mysql.ceiling(text) → bigint`</a> | 向上取整。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L122-L135) |

## conv {#conv}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-conv-bigint-integer-integer-dd75c46b" href="#mysql-conv-bigint-integer-integer-dd75c46b">`mysql.conv(bigint, integer, integer) → text`</a> | 在指定进制之间转换数字。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L548-L573) |
| <a id="mysql-conv-pg-catalog-text-integer-integer-7373e8ac" href="#mysql-conv-pg-catalog-text-integer-integer-7373e8ac">`mysql.conv(text, integer, integer) → text`</a> | 在指定进制之间转换数字。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L610-L679) |

## floor {#floor}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-floor-pg-catalog-text-60828ba7" href="#mysql-floor-pg-catalog-text-60828ba7">`mysql.floor(text) → bigint`</a> | 向下取整。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L137-L149) |

## int_div {#int_div}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-int-div-mysql-hexlit-mysql-hexlit-1a0ad10b" href="#mysql-int-div-mysql-hexlit-mysql-hexlit-1a0ad10b">`mysql.int_div(mysql.hexlit, mysql.hexlit) → bigint`</a> | 计算 MySQL DIV 的整数商。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L328-L329) |
| <a id="mysql-int-div-mysql-hexlit-numeric-aed8e2f9" href="#mysql-int-div-mysql-hexlit-numeric-aed8e2f9">`mysql.int_div(mysql.hexlit, numeric) → bigint`</a> | 计算 MySQL DIV 的整数商。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L324-L325) |
| <a id="mysql-int-div-numeric-mysql-hexlit-e87b8609" href="#mysql-int-div-numeric-mysql-hexlit-e87b8609">`mysql.int_div(numeric, mysql.hexlit) → bigint`</a> | 计算 MySQL DIV 的整数商。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/50-bin.sql#L326-L327) |
| <a id="mysql-int-div-numeric-numeric-dbd8bdaf" href="#mysql-int-div-numeric-numeric-dbd8bdaf">`mysql.int_div(numeric, numeric) → bigint`</a> | 计算 MySQL DIV 的整数商。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/31-op-math.sql#L1414-L1416) |

## log {#log}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-log-bigint-f94f61f6" href="#mysql-log-bigint-f94f61f6">`mysql.log(bigint) → numeric`</a> | 计算对数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L450-L462) |
| <a id="mysql-log-integer-0122c3fb" href="#mysql-log-integer-0122c3fb">`mysql.log(integer) → numeric`</a> | 计算对数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L464-L476) |
| <a id="mysql-log-numeric-e67435f4" href="#mysql-log-numeric-e67435f4">`mysql.log(numeric) → numeric`</a> | 计算对数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L436-L448) |
| <a id="mysql-log-smallint-68156841" href="#mysql-log-smallint-68156841">`mysql.log(smallint) → numeric`</a> | 计算对数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L478-L490) |

## log2 {#log2}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-log2-double-precision-e1659633" href="#mysql-log2-double-precision-e1659633">`mysql.log2(double precision) → numeric`</a> | 计算以 2 为底的对数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L715-L727) |
| <a id="mysql-log2-numeric-21b554ed" href="#mysql-log2-numeric-21b554ed">`mysql.log2(numeric) → numeric`</a> | 计算以 2 为底的对数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L729-L741) |

## mod {#mod}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-mod-bigint-bigint-2233b792" href="#mysql-mod-bigint-bigint-2233b792">`mysql.mod(bigint, bigint) → bigint`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L187-L203) |
| <a id="mysql-mod-bigint-pg-catalog-text-87bb58a4" href="#mysql-mod-bigint-pg-catalog-text-87bb58a4">`mysql.mod(bigint, text) → numeric`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L310-L329) |
| <a id="mysql-mod-integer-integer-5ea4b31d" href="#mysql-mod-integer-integer-5ea4b31d">`mysql.mod(integer, integer) → integer`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L169-L185) |
| <a id="mysql-mod-integer-pg-catalog-text-8b9e7f39" href="#mysql-mod-integer-pg-catalog-text-8b9e7f39">`mysql.mod(integer, text) → numeric`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L289-L308) |
| <a id="mysql-mod-mysql-smallint-mysql-smallint-fd9dcd5d" href="#mysql-mod-mysql-smallint-mysql-smallint-fd9dcd5d">`mysql.mod(mysql."smallint", mysql."smallint") → mysql."smallint"`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L151-L167) |
| <a id="mysql-mod-mysql-smallint-pg-catalog-text-e16e9892" href="#mysql-mod-mysql-smallint-pg-catalog-text-e16e9892">`mysql.mod(mysql."smallint", text) → numeric`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L268-L287) |
| <a id="mysql-mod-numeric-numeric-7024ca36" href="#mysql-mod-numeric-numeric-7024ca36">`mysql.mod(numeric, numeric) → numeric`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/31-op-math.sql#L1408-L1409) |
| <a id="mysql-mod-numeric-pg-catalog-text-583d9ca9" href="#mysql-mod-numeric-pg-catalog-text-583d9ca9">`mysql.mod(numeric, text) → numeric`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L352-L371) |
| <a id="mysql-mod-pg-catalog-text-bigint-f6113ac0" href="#mysql-mod-pg-catalog-text-bigint-f6113ac0">`mysql.mod(text, bigint) → numeric`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L247-L266) |
| <a id="mysql-mod-pg-catalog-text-integer-ce7a6714" href="#mysql-mod-pg-catalog-text-integer-ce7a6714">`mysql.mod(text, integer) → numeric`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L226-L245) |
| <a id="mysql-mod-pg-catalog-text-mysql-smallint-6c8d37c0" href="#mysql-mod-pg-catalog-text-mysql-smallint-6c8d37c0">`mysql.mod(text, mysql."smallint") → numeric`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L205-L224) |
| <a id="mysql-mod-pg-catalog-text-numeric-f0e49133" href="#mysql-mod-pg-catalog-text-numeric-f0e49133">`mysql.mod(text, numeric) → numeric`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L331-L350) |
| <a id="mysql-mod-pg-catalog-text-pg-catalog-text-a4743d85" href="#mysql-mod-pg-catalog-text-pg-catalog-text-a4743d85">`mysql.mod(text, text) → numeric`</a> | 计算除法余数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L373-L394) |

## rand {#rand}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-rand-b49be1ac" href="#mysql-rand-b49be1ac">`mysql.rand() → numeric`</a> | 生成伪随机数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L396-L404) |
| <a id="mysql-rand-bigint-7b1612df" href="#mysql-rand-bigint-7b1612df">`mysql.rand(bigint) → numeric`</a> | 生成伪随机数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L416-L424) |
| <a id="mysql-rand-integer-bde42c83" href="#mysql-rand-integer-bde42c83">`mysql.rand(integer) → numeric`</a> | 生成伪随机数。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L406-L414) |

## round {#round}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-round-integer-6d42f479" href="#mysql-round-integer-6d42f479">`mysql.round(integer) → integer`</a> | 按指定精度四舍五入。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L6-L18) |
| <a id="mysql-round-integer-integer-2b9aff3f" href="#mysql-round-integer-integer-2b9aff3f">`mysql.round(integer, integer) → integer`</a> | 按指定精度四舍五入。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L20-L32) |
| <a id="mysql-round-numeric-fe545eee" href="#mysql-round-numeric-fe545eee">`mysql.round(numeric) → integer`</a> | 按指定精度四舍五入。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L34-L46) |
| <a id="mysql-round-numeric-integer-657da1c9" href="#mysql-round-numeric-integer-657da1c9">`mysql.round(numeric, integer) → numeric`</a> | 按指定精度四舍五入。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L48-L60) |
| <a id="mysql-round-pg-catalog-text-d71e8fce" href="#mysql-round-pg-catalog-text-d71e8fce">`mysql.round(text) → numeric`</a> | 按指定精度四舍五入。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L62-L74) |
| <a id="mysql-round-pg-catalog-text-integer-4226b205" href="#mysql-round-pg-catalog-text-integer-4226b205">`mysql.round(text, integer) → numeric`</a> | 按指定精度四舍五入。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L76-L95) |

## sqrt {#sqrt}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-sqrt-bigint-9161457d" href="#mysql-sqrt-bigint-9161457d">`mysql.sqrt(bigint) → numeric`</a> | 计算平方根。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L506-L518) |
| <a id="mysql-sqrt-integer-cceee0e0" href="#mysql-sqrt-integer-cceee0e0">`mysql.sqrt(integer) → numeric`</a> | 计算平方根。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L520-L532) |
| <a id="mysql-sqrt-numeric-3560a434" href="#mysql-sqrt-numeric-3560a434">`mysql.sqrt(numeric) → numeric`</a> | 计算平方根。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L492-L504) |
| <a id="mysql-sqrt-smallint-3a1f1b6a" href="#mysql-sqrt-smallint-3a1f1b6a">`mysql.sqrt(smallint) → numeric`</a> | 计算平方根。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L534-L546) |

## truncate {#truncate}

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-truncate-numeric-integer-533fffe2" href="#mysql-truncate-numeric-integer-533fffe2">`mysql.truncate(numeric, integer) → numeric`</a> | 按指定小数位数截断数值。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/43-func-num.sql#L426-L434) |
