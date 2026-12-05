---
title: "pg_mysql 对象索引"
description: "Mimus 19.0.1 上一次全新安装 pg_mysql 1.0 的对象清单、SQL 签名与源码定义。"
weight: 20
---

本索引只统计 Mimus 19.0.1 上一次全新安装 pg_mysql 1.0 得到的对象，源码对应 [pg_mysql 提交 `0d51adc`](https://github.com/pgsty/pg_mysql/commit/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3)。从这次安装快照到 r4 的变更，见[源码对比（截至 `1e631f9`）](https://github.com/pgsty/pg_mysql/compare/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3...1e631f9802c5ae449d6ca93d5326dc5e2e0418df)。

可[按名称查函数](functions/#names)、按[符号和操作数类型查运算符](operators/)，也可从 [information_schema 视图](views/#mys_informa_schema)查到 PostgreSQL 端的对象名。每个签名均有独立页内锚点。

## SQL 对象 {#objects}

| 类别 | 条目数 | 查询内容 |
|---|---|---|
| [Schema](/zh/docs/mysql/reference/objects/schemas/) | 4 | 从 PostgreSQL 与 MySQL 两端查找扩展的命名空间。 |
| [类型与域](/zh/docs/mysql/reference/objects/types/) | 97 | 3 个二进制基础类型、23 个域、71 个枚举。 |
| [排序规则](/zh/docs/mysql/reference/objects/collations/) | 5 | 查找字符比较规则或核对列的排序依赖。 |
| [类型转换](/zh/docs/mysql/reference/objects/casts/) | 88 | 80 个赋值转换，8 个隐式转换。 |
| [函数](/zh/docs/mysql/reference/objects/functions/) | 1859 | 按名称找到函数，再按参数类型选择重载。 |
| [聚合](/zh/docs/mysql/reference/objects/aggregates/) | 7 | 按输入类型查找聚合，核对每组结果的返回类型。 |
| [运算符](/zh/docs/mysql/reference/objects/operators/) | 665 | 先匹配符号，再核对左右操作数类型。左侧为 NONE 表示一元前缀运算符。 |
| [元数据视图](/zh/docs/mysql/reference/objects/views/) | 20 | 在 MySQL 方言中使用 MySQL 名称，在 psql 中使用 PostgreSQL 名称。用途栏注明 SHOW 和待处理外键所用的视图。 |
| [元数据表](/zh/docs/mysql/reference/objects/tables/) | 180 | 这些实体表提供兼容元数据。预置行数取自全新安装，Performance Schema 的表初始为空。 |
| [索引访问方法、运算符类与族](/zh/docs/mysql/reference/objects/access-methods/) | 51 | 1 个访问方法、27 个运算符类、23 个运算符族。 |

## 索引与约束依赖 {#dependencies}

| 类别 | 条目数 | 查询内容 |
|---|---|---|
| [运算符族成员](/zh/docs/mysql/reference/objects/family-members/) | 168 | 127 项策略运算符、41 项支持函数注册。 |
| [表索引](/zh/docs/mysql/reference/objects/indexes/) | 119 | 61 个显式创建的索引，58 个主键配套索引。 |
| [主键与域检查约束](/zh/docs/mysql/reference/objects/constraints/) | 71 | 58 个主键、13 个域检查约束。 |
| [元数据 schema 的非空约束](/zh/docs/mysql/reference/objects/nullability-catalog/) | 341 | 按所属表的首字母查找 Performance Schema 以外各元数据表的列非空约束。 |
| [performance_schema.events_* 非空约束](/zh/docs/mysql/reference/objects/nullability-events/) | 481 | 查找 Performance Schema 事件表的约束名和列定义。 |
| [其他 performance_schema 表的非空约束](/zh/docs/mysql/reference/objects/nullability-performance/) | 589 | 查找 Performance Schema 其余表的约束名和列定义。 |

## 版本与计数口径 {#coverage}

源码链接指向这次安装使用的文件和行号。**生成定义**指向创建该对象的 SQL 语句，**C** 指向 SQL 入口调用的 C 实现。

这次安装的 4,745 个索引条目包括 2,976 个直接扩展成员和 1,769 个依赖对象（族成员、表索引和约束）。PostgreSQL 还将 497 个自动派生类型登记为扩展成员。180 张表和 20 个视图各有一个同名行类型，200 个行类型和 97 个声明类型又各有一个数组类型。行类型按关系名查，数组按元素类型查。这 497 个派生类型随所属定义说明，不另计入条目数。每个重载计一项，类型的前置声明和完整定义合计一项。

种子数据随目标表列出。PUBLIC 获得扩展 schema 的 USAGE 以及各表和视图的 SELECT，并对 mysql.dual 具有 REFERENCES。限制执行权限的函数在各自条目中说明。 [表与视图授权](https://github.com/pgsty/pg_mysql/blob/0d51adcf5151ca5c98bc61de84f287ec3b4fe4a3/sql/baseline/90-grant.sql#L6-L31)
