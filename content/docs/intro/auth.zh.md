---
title: "用 PostgreSQL 客户端连接"
description: "配置扩展前，先核对原生连接、登录角色和目标数据库。"
weight: 15
---

先取得本实例的主机、端口、登录角色和数据库名。在数据库主机上，实例属主也可以走已配置的 Unix 套接字。用 libpq 环境变量 `PGHOST`、`PGPORT`、`PGUSER`、`PGDATABASE` 指定目标，然后执行：

```sh
psql -X -c 'SELECT current_database(), current_user, version()'
psql -X -c 'SHOW mimus_required_features'
```

核对构建时使用该 Mimus 安装目录的 `psql`。原生连接遵循 PostgreSQL 的认证和授权规则，加密与复制扩展由管理员创建。MySQL、TDS 客户端各自通过相应监听器协商认证，应分别验证登录。[PostgreSQL 客户端认证](https://www.postgresql.org/docs/19/client-authentication.html)
