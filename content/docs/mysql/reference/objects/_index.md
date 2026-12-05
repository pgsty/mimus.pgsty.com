---
title: "pg_mysql object index"
description: "Object counts, SQL signatures and source definitions from one fresh installation of pg_mysql 1.0 on Mimus 19.0.1."
weight: 20
---

All counts in this index come from one fresh installation of pg_mysql 1.0 on Mimus 19.0.1. Its source matches [pg_mysql commit `0d51adc`](https://github.com/pgsty/pg_mysql/commit/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3). For changes between this snapshot and r4, see the [source comparison through `1e631f9`](https://github.com/pgsty/pg_mysql/compare/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3...1e631f9802c5ae449d6ca93d5326dc5e2e0418df).

Look up a [function by name](functions/#names), match an [operator and its operands](operators/), or find the PostgreSQL object behind an [information_schema view](views/#mys_informa_schema). Each signature has a permanent page anchor.

## SQL objects {#objects}

| Category | Entries | Look up |
|---|---|---|
| [Schemas](/docs/mysql/reference/objects/schemas/) | 4 | Namespace names as seen from PostgreSQL and MySQL. |
| [Types and domains](/docs/mysql/reference/objects/types/) | 97 | 3 binary base types, 23 domains and 71 enumerations. |
| [Collations](/docs/mysql/reference/objects/collations/) | 5 | Choose a collation for character comparisons or check a column’s ordering dependency. |
| [Casts](/docs/mysql/reference/objects/casts/) | 88 | 80 assignment and 8 implicit casts. |
| [Functions](/docs/mysql/reference/objects/functions/) | 1859 | Find a function by name, then choose the overload that matches the argument types. |
| [Aggregates](/docs/mysql/reference/objects/aggregates/) | 7 | SQL aggregates, their input types and the result produced for a group. |
| [Operators](/docs/mysql/reference/objects/operators/) | 665 | Match the symbol and both operand types. NONE in the left slot denotes a unary prefix operator. |
| [Metadata views](/docs/mysql/reference/objects/views/) | 20 | Query the MySQL name through the dialect or the PostgreSQL name from psql. SHOW helpers and the pending foreign key view are identified by their purpose. |
| [Metadata tables](/docs/mysql/reference/objects/tables/) | 180 | These physical tables provide compatibility metadata. Seed counts describe a fresh install. Performance Schema tables start empty. |
| [Index access method, classes and families](/docs/mysql/reference/objects/access-methods/) | 51 | 1 access method, 27 operator classes and 23 operator families. |

## Index and constraint dependencies {#dependencies}

| Category | Entries | Look up |
|---|---|---|
| [Operator family members](/docs/mysql/reference/objects/family-members/) | 168 | 127 strategy operators and 41 support function registrations. |
| [Table indexes](/docs/mysql/reference/objects/indexes/) | 119 | 61 explicit indexes and 58 indexes backing primary keys. |
| [Primary keys and domain checks](/docs/mysql/reference/objects/constraints/) | 71 | 58 primary keys and 13 domain checks. |
| [NOT NULL in metadata schemas](/docs/mysql/reference/objects/nullability-catalog/) | 341 | Column constraints in the compatibility catalogs outside Performance Schema, ordered by the owning table’s initial. |
| [NOT NULL in performance_schema.events_*](/docs/mysql/reference/objects/nullability-events/) | 481 | Catalog constraint names and column definitions for Performance Schema event tables. |
| [NOT NULL in other performance_schema tables](/docs/mysql/reference/objects/nullability-performance/) | 589 | Catalog constraint names and column definitions for the remaining Performance Schema tables. |

## Version and counting rules {#coverage}

Source links point to the files and lines used for this installation. **Generated definition** links to the SQL statement that created the object. **C** links to the C implementation of the SQL entry point.

The 4,745 entries in this installation include 2,976 direct extension members and 1,769 dependent objects (family entries, table indexes and constraints). PostgreSQL also records 497 derived types as extension members. These comprise one row type for each of the 180 tables and 20 views, and one array type for each of those 200 row types and the 97 declared types. Look up a row type under its relation’s name, or an array under its element type. Counts exclude those derived types. Each overload counts once. A type’s forward declaration and completed definition share one entry.

Seed rows are documented with their tables. PUBLIC receives schema USAGE and SELECT on the extension tables and views, plus REFERENCES on mysql.dual. Restricted function privileges are noted with the relevant function. [Relation grants](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/90-grant.sql#L6-L31)
