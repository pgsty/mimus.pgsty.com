---
title: "Schema"
description: "从 PostgreSQL 与 MySQL 两端查找扩展的命名空间。"
weight: 10
---

从 PostgreSQL 与 MySQL 两端查找扩展的命名空间。

| 对象签名 | 用途 | 源码定义 |
|---|---|---|
| <a id="mys-informa-schema-ac87385a" href="#mys-informa-schema-ac87385a">`mys_informa_schema`</a> | 承载 MySQL 的 information_schema 元数据。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/00-init.sql#L17-L17) |
| <a id="mys-sys-8556caef" href="#mys-sys-8556caef">`mys_sys`</a> | 承载 MySQL 的 sys 库。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/00-init.sql#L25-L25) |
| <a id="mysql-622f1d3c" href="#mysql-622f1d3c">`mysql`</a> | 存放方言函数、运算符、类型和兼容关系。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/00-init.sql#L7-L7) |
| <a id="performance-schema-715cb28d" href="#performance-schema-715cb28d">`performance_schema`</a> | 提供 Performance Schema 查询所需的表结构。 | [SQL](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/00-init.sql#L20-L20) |
