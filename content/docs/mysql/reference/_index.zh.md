---
title: "服务器配置与认证"
description: "配置监听地址、目标库、方言、口令认证与 TLS。"
weight: 20
---

## SQL 对象索引 {#objects}

按安装后的签名查找函数重载、运算符、类型和 MySQL 元数据表或视图。[pg_mysql 1.0 对象索引](/zh/docs/mysql/reference/objects/)

## 核对实例的实际参数 {#parameters}

管理员用原生 `psql` 查询。以下是 `pg_mysql` 1.0 注册的全部 14 个 PostgreSQL 参数。 `boot_val` 是编译默认值，`setting` 是当前后端的有效值。MySQL 的 `@@` 变量另有命名，例如 `SELECT @@max_allowed_packet` 读取包长，而 PostgreSQL 配置项带有 `mysql.` 前缀。

```sql
SELECT name, boot_val, setting, unit, context, pending_restart
FROM pg_settings WHERE name LIKE 'mysql.%' ORDER BY name;
```

### 需要重启的集群参数 {#restart}

| 参数 | 默认值与取值 | 作用 |
|---|---|---|
| `mysql.listener_on` | 默认 `on`，布尔值 | 模块预加载后启用 MySQL TCP 监听。设为 `off` 后，下次启动时关闭该协议入口。 |
| `mysql.port` | 默认 `3306`，整数 0–65535 | `0` 关闭监听。原生 PostgreSQL 默认使用 5432。 |
| `mysql.listen_addresses` | 默认未设置。主机名或 IP 列表，以逗号分隔，或取 `*` | 未设置或空串时继承 PostgreSQL 的 `listen_addresses`。继承到空列表时关闭 TCP。可为应用指定监听网卡。 |
| `mysql.auth_cache_size` | 默认 `1024`，整数 0–1000000 项 | 快速认证共享缓存可容纳的用户数。设为 `0` 时，每次口令登录都走完整认证。 |
| `mysql.rsa_private_key_file` | 默认 `mysql_rsa_private_key.pem`，文件路径 | 无 TLS 时完整认证使用的 RSA 私钥。相对路径以数据目录为起点，OpenSSL 构建在缺少该文件时生成密钥。空路径关闭 RSA 密钥加载。 |
| `mysql.auto_create_extension` | 默认 `on`，布尔值 | 首个通过认证的 MySQL 超级用户连接可在收到登录成功响应前自动安装缺失的扩展。普通用户连接需要管理员提前安装。备库和二进制升级期间禁止自动安装。 |

### 重载生效的集群参数 {#reload}

修改实例实际使用的配置，并在 PostgreSQL 管理会话执行 `SELECT pg_reload_conf();`。重新连接以验证握手参数和目标库。

| 参数 | 默认值与取值 | 客户端何时能看到变化 |
|---|---|---|
| `mysql.database` | 默认 `postgres`，PostgreSQL 数据库名 | 新连接进入指定库。先建库并在其中安装扩展；既有连接仍留在原库。 |
| `mysql.compat_version` | 默认 `5.7.32-log`，字符串 | 可重载，格式为 `主.次.修订`，可带 `-后缀`。握手、`VERSION()` 和 `@@version` 返回完整字符串。数字部分决定握手排序规则和哪些版本条件注释会执行。重载时遇到无效值会保留当前有效版本。 |
| `mysql.default_authentication_plugin` | `caching_sha2_password`（默认）或 `mysql_clear_password` | 下次登录握手时通告，服务端核验该角色的 PostgreSQL 凭证。 |
| `mysql.max_allowed_packet` | 默认 `67108864`，整数 1024–1073741823 **字节** | 限制传入的 MySQL 消息和预处理语句累计的 long data。用 `SELECT @@max_allowed_packet` 查询有效值。 |
| `mysql.deadlock_timeout` | 默认 `50ms`，0–2147483647 毫秒 | 设置 MySQL 会话的动态默认值。正值同时将 `log_lock_waits` 默认设为 off；零继承 PostgreSQL 默认行为。显式实例、角色、库或会话设置优先。 |

重载 `mysql.compat_version` 后，如果版本条件注释让 `?` 占位符的个数或位置发生变化，再次执行该预处理语句会收到错误 `1615`（`HY000`）。此时应重新准备语句，并按新版本绑定参数。参数位置相同的语句可以在原连接上继续执行。

### 会话参数 {#session}

| 参数 | 默认值与取值 | 作用范围 |
|---|---|---|
| `mysql.parser` | `mysql`（默认）、`postgres`；别名 `postgresql` | 选择 MySQL 连接后续语句所用语法，仍返回 MySQL 数据包。原生连接使用 PostgreSQL 解析器。 |
| `mysql.statement_rollback` | 默认 `on`，布尔值 | MySQL 事务中普通语句出错时回滚到隐式保存点。关闭后，语句错误可能导致整个事务失败。死锁与序列化失败需要重试整笔事务。 |
| `mysql.default_collation` | 字符串，默认 `case_insensitive`，还可用 `case_sensitive`、`ignore_accents`、MySQL 排序规则名；`default` 或空串取数据库默认值 | 后续 MySQL DDL 创建字符列时，列和表都未指定排序规则才使用此值。MySQL 名称按方言规则映射。已有列沿用原定义。 |

应用可在自己的连接中修改会话参数。例如，在 `mysql` 中切换解析器，经同一连接执行 PostgreSQL SQL，然后切回。

```sql
SELECT set_config('mysql.parser', 'postgres', false);
SELECT current_database(), 42::integer;
SELECT set_config('mysql.parser', 'mysql', false);
```

## 允许客户端接入 {#authentication}

监听启用后，连接认证取决于目标 PostgreSQL 库、角色、TLS 和匹配的 HBA 规则。[配置口令、HBA 与 TLS](/zh/docs/mysql/reference/authentication/)

## 到哪里找对应的 schema {#schemas}

用原生 `psql` 进入 `mysql.database` 指定的数据库。业务 schema 与[扩展 schema](/zh/docs/mysql/architecture/#schemas) 位于同一个库中。连接其他原生库时，看到的是该库自己的目录和已安装扩展。
