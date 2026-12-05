---
title: "元数据视图"
description: "在 MySQL 方言中使用 MySQL 名称，在 psql 中使用 PostgreSQL 名称。用途栏注明 SHOW 和待处理外键所用的视图。"
weight: 80
---

在 MySQL 方言中使用 MySQL 名称，在 psql 中使用 PostgreSQL 名称。用途栏注明 SHOW 和待处理外键所用的视图。

## mys_informa_schema {#mys_informa_schema}

| PostgreSQL 对象 | MySQL 名称 | 用途 | 源码定义 |
|---|---|---|---|
| <a id="mys-informa-schema-columns-9c6e19d5" href="#mys-informa-schema-columns-9c6e19d5">`mys_informa_schema.columns`</a> | `information_schema.columns` | 列序、类型、默认值、键和生成表达式。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L252-L409) |
| <a id="mys-informa-schema-empty-global-variables-2fa1da57" href="#mys-informa-schema-empty-global-variables-2fa1da57">`mys_informa_schema.empty_global_variables`</a> | `information_schema.empty_global_variables` | 供 SHOW GLOBAL VARIABLES 读取的全局系统变量名和值。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L186-L189) |
| <a id="mys-informa-schema-empty-session-variables-69de2565" href="#mys-informa-schema-empty-session-variables-69de2565">`mys_informa_schema.empty_session_variables`</a> | `information_schema.empty_session_variables` | 供 SHOW VARIABLES 读取的会话系统变量名和值。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L181-L184) |
| <a id="mys-informa-schema-functions-04ef81e2" href="#mys-informa-schema-functions-04ef81e2">`mys_informa_schema.functions`</a> | `information_schema.functions` | 供 SHOW FUNCTION 或 PROCEDURE STATUS 读取的例程名称和属性。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L218-L233) |
| <a id="mys-informa-schema-indexs-fdbcc39b" href="#mys-informa-schema-indexs-fdbcc39b">`mys_informa_schema.indexs`</a> | `information_schema.indexs` | 按 SHOW 所需的格式列出索引列与约束键。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L66-L124) |
| <a id="mys-informa-schema-key-column-usage-0734afbd" href="#mys-informa-schema-key-column-usage-0734afbd">`mys_informa_schema.key_column_usage`</a> | `information_schema.key_column_usage` | 键所涉及的列及外键引用列。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L700-L745) |
| <a id="mys-informa-schema-parameters-6ca2af61" href="#mys-informa-schema-parameters-6ca2af61">`mys_informa_schema.parameters`</a> | `information_schema.parameters` | 例程参数的位置、名称和 SQL 类型。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L576-L596) |
| <a id="mys-informa-schema-partitions-6920e669" href="#mys-informa-schema-partitions-6920e669">`mys_informa_schema.partitions`</a> | `information_schema.partitions` | 分区名、分区方式和系统目录估算值。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L126-L178) |
| <a id="mys-informa-schema-procedures-ff69daeb" href="#mys-informa-schema-procedures-ff69daeb">`mys_informa_schema.procedures`</a> | `information_schema.procedures` | 供 SHOW FUNCTION 或 PROCEDURE STATUS 读取的例程名称和属性。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L235-L250) |
| <a id="mys-informa-schema-referential-constraints-7ebe3489" href="#mys-informa-schema-referential-constraints-7ebe3489">`mys_informa_schema.referential_constraints`</a> | `information_schema.referential_constraints` | 外键、引用表及引用动作。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L747-L772) |
| <a id="mys-informa-schema-routines-705b240f" href="#mys-informa-schema-routines-705b240f">`mys_informa_schema.routines`</a> | `information_schema.routines` | 从 pg_proc 读取的过程与函数元数据。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L411-L542) |
| <a id="mys-informa-schema-schemata-36c5b695" href="#mys-informa-schema-schemata-36c5b695">`mys_informa_schema.schemata`</a> | `information_schema.schemata` | 按 PostgreSQL schema 列出 MySQL 数据库名。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L38-L47) |
| <a id="mys-informa-schema-statistics-34f15fdb" href="#mys-informa-schema-statistics-34f15fdb">`mys_informa_schema.statistics`</a> | `information_schema.statistics` | 每个索引键占一行，列出键序及前缀长度。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L11-L36) |
| <a id="mys-informa-schema-table-constraints-96e7b421" href="#mys-informa-schema-table-constraints-96e7b421">`mys_informa_schema.table_constraints`</a> | `information_schema.table_constraints` | 各表的约束名称和种类。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L670-L698) |
| <a id="mys-informa-schema-tables-08b7400d" href="#mys-informa-schema-tables-08b7400d">`mys_informa_schema.tables`</a> | `information_schema.tables` | 表与视图的名称及 MySQL 表类型。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L191-L216) |
| <a id="mys-informa-schema-triggers-7e494204" href="#mys-informa-schema-triggers-7e494204">`mys_informa_schema.triggers`</a> | `information_schema.triggers` | 触发器名称、触发时机及动作元数据。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L598-L641) |
| <a id="mys-informa-schema-views-429606ef" href="#mys-informa-schema-views-429606ef">`mys_informa_schema.views`</a> | `information_schema.views` | 视图名称和 MySQL 兼容属性。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L49-L64) |

## mysql {#mysql}

| PostgreSQL 对象 | MySQL 名称 | 用途 | 源码定义 |
|---|---|---|---|
| <a id="mysql-dual-c22c2ed6" href="#mysql-dual-c22c2ed6">`mysql.dual`</a> | `mysql.dual` | 为 FROM DUAL 表达式查询提供一行占位数据。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L6-L6) |
| <a id="mysql-pending-foreign-keys-b014b082" href="#mysql-pending-foreign-keys-b014b082">`mysql.pending_foreign_keys`</a> | `mysql.pending_foreign_keys` | 列出等待引用表就绪的外键定义。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L646-L666) |
| <a id="mysql-proc-33bbfe59" href="#mysql-proc-33bbfe59">`mysql.proc`</a> | `mysql.proc` | 从 pg_proc 读取的过程与函数元数据。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/85-view.sql#L545-L573) |
