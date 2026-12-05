---
title: "排序规则"
description: "查找字符比较规则或核对列的排序依赖。"
weight: 30
---

查找字符比较规则或核对列的排序依赖。

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mysql-case-insensitive-ff800236" href="#mysql-case-insensitive-ff800236">`mysql.case_insensitive`</a> | ICU 二级比较，忽略大小写。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/10-type.sql#L51-L51) |
| <a id="mysql-case-sensitive-119bf37d" href="#mysql-case-sensitive-119bf37d">`mysql.case_sensitive`</a> | 采用 C 排序规则，区分大小写。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/10-type.sql#L61-L61) |
| <a id="mysql-ignore-accents-a51d9d7b" href="#mysql-ignore-accents-a51d9d7b">`mysql.ignore_accents`</a> | ICU 一级比较并启用大小写层级，忽略重音。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/10-type.sql#L52-L52) |
| <a id="mysql-utf8mb4-bin-b5f43f6f" href="#mysql-utf8mb4-bin-b5f43f6f">`mysql.utf8mb4_bin`</a> | 按 Unicode 码点排序并使用 PAD SPACE 规则。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L13-L14) |
| <a id="mysql-utf8mb4-general-ci-73c9e197" href="#mysql-utf8mb4-general-ci-73c9e197">`mysql.utf8mb4_general_ci`</a> | 使用 MySQL general_ci 的比较权重及 PAD SPACE 规则。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L9-L10) |
