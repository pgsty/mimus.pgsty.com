---
title: "Collations"
description: "Choose a collation for character comparisons or check a column’s ordering dependency."
weight: 30
---

Choose a collation for character comparisons or check a column’s ordering dependency.

| Signature | Purpose | Source definition |
|---|---|---|
| <a id="mysql-case-insensitive-ff800236" href="#mysql-case-insensitive-ff800236">`mysql.case_insensitive`</a> | ICU secondary strength, ignoring case. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/10-type.sql#L51-L51) |
| <a id="mysql-case-sensitive-119bf37d" href="#mysql-case-sensitive-119bf37d">`mysql.case_sensitive`</a> | C collation for case-sensitive ordering. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/10-type.sql#L61-L61) |
| <a id="mysql-ignore-accents-a51d9d7b" href="#mysql-ignore-accents-a51d9d7b">`mysql.ignore_accents`</a> | ICU primary strength with case level enabled. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/10-type.sql#L52-L52) |
| <a id="mysql-utf8mb4-bin-b5f43f6f" href="#mysql-utf8mb4-bin-b5f43f6f">`mysql.utf8mb4_bin`</a> | Unicode code-point order with PAD SPACE. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L13-L14) |
| <a id="mysql-utf8mb4-general-ci-73c9e197" href="#mysql-utf8mb4-general-ci-73c9e197">`mysql.utf8mb4_general_ci`</a> | MySQL general_ci comparison weights and PAD SPACE. | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/55-index.sql#L9-L10) |
