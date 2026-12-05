---
title: "MySQL"
description: "用 MySQL 客户端连接 Mimus 19.0.1，通过 PostgreSQL 读回同一张表。"
weight: 50
icon: "fa-solid fa-fish"
menus: {"main":{"identifier":"docs-mysql","parent":"docs","weight":50,"params":{"icon":"fa-solid fa-fish"}}}
---

MySQL 客户端可以在 TCP 3306 端口建表，PostgreSQL 客户端可以在 5432 端口读到这张表。Mimus 19.0.1 使用 PostgreSQL 19.0、源自 OpenHalo 的内核钩子和独立的 `pg_mysql` 1.0 扩展。两种连接共享表和角色，均能读到其他会话已提交的数据，各自使用自己的线缆协议和 SQL 方言。

## 我连的是哪个数据库？ {#mapping}

所有 MySQL 连接进入 `mysql.database` 指定的 PostgreSQL 数据库，默认是 `postgres`。其中每个 MySQL「数据库」对应一个 PostgreSQL schema。按起步示例，`mysql … app` 选中 `app` schema，`psql -d postgres` 可以用 `app.notes` 访问其中的表。MySQL 的 `USE` 切换当前连接选用的 schema。

## 第一次连接 {#try}

[安装与首次连接](/zh/docs/mysql/quickstart/)从配套源码开始，走通普通用户登录、写入一行和 PostgreSQL 读回。需要让其他主机访问或调整已有服务时，参阅[服务器配置与认证](/zh/docs/mysql/reference/)。

## 迁移应用之前 {#gaps}

先查用来标识行的键，再查读取这些行的事务。无符号 64 位键可能超出支持范围，可写的 `REPEATABLE READ` 事务中两次普通读取也可能读到不同的提交。核对源库取值，用应用实际使用的驱动重放一笔完整事务。[SQL 与类型](/zh/docs/mysql/compatibility/) · [已测驱动](/zh/docs/mysql/drivers/) · [迁移与恢复](/zh/docs/mysql/operations/) · [限制与排障](/zh/docs/mysql/status/)

## 工作原理 {#source}

协议与语法来自 OpenHalo。Mimus 将 300/301 内核补丁与独立构建的扩展配套使用。[MySQL 内核补丁](/zh/docs/patches/mysql/) · [源码版本与署名](/zh/docs/mysql/architecture/)

业务还需要 SQL Server 协议时，请使用另一实例。更多方言语法可查阅 PG.CENTER 的 OpenHalo 手册。[实例配置](/zh/docs/intro/architecture/#connections) · [OpenHalo 参考手册](https://doc.pg.center/zh/openhalo/)
