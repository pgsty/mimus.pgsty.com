---
title: "SQL 接口"
description: "silo_api 的 11 个函数及其参数、权限与限制。"
weight: 20
icon: fa-solid fa-database
---

> [!NOTE]
> `silo_api` 公有 SQL 接口在 MVP 版本中属于**预览（Preview）**功能。调用方必须使用独立的普通应用 SQL 角色连接（不能使用安装所有者），且写函数必须在 `Read Committed` 隔离级别下执行。

公有 SQL 接口仅包含以下 11 个位于 `silo_api` schema 下的函数。`silo` schema 中的同名函数与基表属于内部私有实现，业务应用严禁直接调用或查询。

## 调用约定 {#calling-contract}

- 授权检查依据 `session_user`，执行 `SET ROLE` 会被拒绝。安装所有者（`silo_owner`）及其成员角色不能调用 `silo_api` 公有函数。
- 调用方需要 `silo_api` 的 `USAGE` 权限、目标函数的 `EXECUTE` 权限，以及 `silo_bucket` 中对应桶 ACL 关系的表权限。函数默认不向 `PUBLIC` 开放，详见[授权](/docs/s3/reference/authorization/)。
- 写函数要求 `Read Committed`（或语义相同的 PostgreSQL `Read Uncommitted`）。在 `Repeatable Read` 或 `Serializable` 下调用写函数会触发 `SQLSTATE 0A000`。
- 对象变更与业务表行可在同一 SQL 事务中原子提交或回滚。独立的 S3 HTTP 请求不会加入该事务。直接 SQL 写入不会触发 S3 桶事件通知。
- 对象键（key）长度为 1–1024 字节；允许零长度 `bytea` 正文。`p_version_id` 传入 SQL `NULL` 表示操作当前版本；若需显式指定 S3 的 `null` 版本，应传入 UUID `'00000000-0000-0000-0000-000000000000'`（不能传字符串 `'null'`）。
- `put_object`、`get_object` 与 `copy_object` 的内联正文上限为 `min(SILO_PG_MAX_OBJECT_SIZE, 256 MiB)`。`read_object` 单次调用最多返回 `8 MiB`（`8388608` 字节）。
- SQL 函数不支持解密 SSE 加密正文，也不允许通过明文写入绕过桶默认加密。所有 SQL 写入均受同步桶策略、桶硬配额、对象锁定保留期与法务保留约束，且不提供治理模式绕过参数。

## 对象函数 {#object-functions}

### `put_object` {#put-object}

```sql
silo_api.put_object(
  p_bucket text, p_key text, p_data bytea,
  p_content_type text DEFAULT 'application/octet-stream',
  p_user_meta jsonb DEFAULT '{}',
  p_if_none_match boolean DEFAULT false,
  p_if_match text DEFAULT NULL
)
RETURNS TABLE (
  object_id bigint, version_id uuid, etag text,
  size bigint, mod_time timestamptz
)
```

要求调用方拥有目标桶 ACL 关系的 `INSERT` 权限。`p_if_none_match = true` 仅在当前不存在对象正文时允许写入（当前版本为删除标记时仍允许写入）。`p_if_match` 接收不带双引号的 ETag 字符串，或用 `'*'` 要求当前正文必须存在。两个条件参数互斥，且启用任一条件均额外要求桶的 `SELECT` 权限。条件在对象发布时原子校验。

`p_user_meta` 必须是值为字符串的扁平 JSON 对象（如 `'{"invoice-id":"1001"}'`），键名不要带 `x-amz-meta-` 前缀。函数会规范化键名并拒绝保留名称、大小写不敏感重复键、回车换行符及非字符串值。规范化后的用户元数据总长上限为 2048 字节，`p_content_type` 上限为 1024 字节且不含回车换行。

### `stat_object` {#stat-object}

```sql
silo_api.stat_object(
  p_bucket text, p_key text, p_version_id uuid DEFAULT NULL
)
RETURNS TABLE (
  object_id bigint, version_id uuid,
  is_latest boolean, is_delete_marker boolean,
  size bigint, actual_size bigint, etag text, content_type text,
  user_meta jsonb, user_tags text, mod_time timestamptz,
  commit_seq bigint, encrypted boolean
)
```

要求桶的 `SELECT` 权限。返回对象元数据（含是否为删除标记），不读取正文且不暴露私有加密密钥。`user_meta` 为去除 `x-amz-meta-` 前缀后的用户元数据；`size` 为存储大小，`actual_size` 为实际明文大小。

### `get_object` {#get-object}

```sql
silo_api.get_object(
  p_bucket text, p_key text, p_version_id uuid DEFAULT NULL
) RETURNS bytea
```

要求桶的 `SELECT` 权限。在 256 MiB 内联上限内一次性返回完整明文正文。若目标版本不存在或为删除标记则返回 `SO001`；若对象已加密则返回 `0A000`。

### `read_object` {#read-object}

```sql
silo_api.read_object(
  p_bucket text, p_key text,
  p_offset bigint DEFAULT 0, p_length bigint DEFAULT 8388608,
  p_version_id uuid DEFAULT NULL, p_object_id bigint DEFAULT NULL
)
RETURNS TABLE (
  object_id bigint, version_id uuid, offset_bytes bigint, data bytea
)
```

要求桶的 `SELECT` 权限。`p_offset` 必须 `>= 0` 且不超过对象末尾；`p_length` 范围为 `0`–`8388608`（8 MiB）。越过对象末尾的读取会自动截断。若传入非空 `p_object_id`，函数会校验目标版本是否仍对应该 `object_id`，不匹配则返回 `SO002`。跨多次调用分段读取时，应固定不可变的 `version_id` 或在只读 `Repeatable Read` 事务中执行。

### `list_objects` {#list-objects}

```sql
silo_api.list_objects(
  p_bucket text, p_prefix text DEFAULT '',
  p_after_key text DEFAULT NULL, p_limit integer DEFAULT 1000
)
RETURNS TABLE (
  object_id bigint, key text, version_id uuid, size bigint,
  etag text, content_type text, mod_time timestamptz, commit_seq bigint
)
```

要求桶的 `SELECT` 权限。列举当前可见对象（不含删除标记），按 `key COLLATE "C"` 排序。`p_limit` 范围为 `0`–`1000`。翻页时将上一页最后一个 `key` 作为 `p_after_key` 传入。该函数不列举历史版本，也不支持 S3 分隔符（delimiter）折叠。

### `delete_object` {#delete-object}

```sql
silo_api.delete_object(
  p_bucket text, p_key text,
  p_version_id uuid DEFAULT NULL, p_if_match text DEFAULT NULL
)
RETURNS TABLE (
  deleted boolean, version_id uuid, is_delete_marker boolean
)
```

要求桶的 `DELETE` 权限（指定 `p_if_match` 时还需 `SELECT`）。省略 `p_version_id` 时按桶版本状态直接删除当前对象或写入删除标记；指定 `p_version_id` 时删除对应版本，若受对象锁定保留期或法务保留保护则返回 `SL003`。

### `copy_object` {#copy-object}

```sql
silo_api.copy_object(
  p_src_bucket text, p_src_key text,
  p_dst_bucket text, p_dst_key text,
  p_src_version_id uuid DEFAULT NULL,
  p_if_none_match boolean DEFAULT false,
  p_if_match text DEFAULT NULL
)
RETURNS TABLE (
  object_id bigint, version_id uuid, etag text,
  size bigint, mod_time timestamptz
)
```

要求源桶 `SELECT` 与目标桶 `INSERT` 权限（设置目标条件时还需目标桶 `SELECT`）。从同一快照读取源对象正文、标签、公开元数据及注解，并原子发布目标对象与注解。拒绝复制加密源对象或加密注解。

## 桶函数 {#bucket-functions}

### `create_bucket` {#create-bucket}

```sql
silo_api.create_bucket(
  p_name text, p_region text DEFAULT 'us-east-1'
)
RETURNS TABLE (
  name text, created_at timestamptz, region text, acl_relation regclass
)
```

建桶权限由 `silo_api.create_bucket(text, text)` 的 `EXECUTE` 授权单独控制。桶名须为 3–63 字节的合法小写 S3 桶名。空地区转为 `'us-east-1'`，`'EU'` 转为 `'eu-west-1'`。创建者自动获得 `silo_bucket` 中新建 `acl_relation` 的 `SELECT`、`INSERT` 和 `DELETE` 权限。

### `bucket_info` 与 `list_buckets` {#bucket-info-and-list}

```sql
silo_api.bucket_info(p_name text)
RETURNS TABLE (
  name text, created_at timestamptz, region text,
  versioning text, acl_relation regclass
)

silo_api.list_buckets()
RETURNS TABLE (
  name text, created_at timestamptz, region text,
  versioning text, acl_relation regclass
)
```

按调用方的桶权限过滤结果：只要在桶 ACL 关系上拥有 `SELECT`、`INSERT` 或 `DELETE` 之一即可查看。若桶不存在或调用方无权限，`bucket_info` 统一返回 `42501` 权限错误，不泄露全局桶目录。

### `drop_bucket` {#drop-bucket}

```sql
silo_api.drop_bucket(p_name text) RETURNS void
```

要求桶 ACL 关系的 `DELETE` 权限，且桶必须完全为空（无当前对象、历史版本或删除标记）。SQL 接口不提供强制删桶参数。

## 错误码与重试 {#errors-and-retries}

应用应按 `SQLSTATE` 分类处理错误，不要仅匹配错误消息文本：

| SQLSTATE | 含义 | 应用处理方式 |
| --- | --- | --- |
| `42501` | 角色身份、函数或桶权限不足 | 检查角色绑定与 `GRANT` 授权；不要循环重试 |
| `22023` | 参数、字节范围、条件或元数据格式非法 | 修正调用入参 |
| `0A000` | 写入隔离级别不支持、对象已加密或桶策略未同步 | 写操作使用 `Read Committed`；加密对象改走 S3 接口 |
| `SO001` | 对象正文或版本不存在（或当前为删除标记） | 按对象缺失处理 |
| `SO002` | ETag 条件不成立或 `p_object_id` 不匹配 | 重新读取最新状态并由业务逻辑决定是否重试 |
| `SO003` | 对象超过 256 MiB 内联 SQL 上限 | 改用 `read_object` 分段读取或 S3 接口 |
| `SO004` | 对象分段数据不完整 | 拒绝结果并排查存储一致性 |
| `SB001` / `SB002` / `SB003` | 桶不存在 / 桶非空 / 桶已存在 | 按业务语义处理 |
| `SL003` | 版本受对象锁定保留期或法务保留保护 | 保留受保护版本；SQL 无治理绕过选项 |
| `SL004` | 桶或对象的锁状态尚未同步 | 确认兼容的写网关进程正常运行 |
| `SQ001` | 超过桶硬配额 | 释放逻辑用量或由管理员调高配额 |
| `SA004` | 注解正文完整性校验失败 | 拒绝损坏数据并排查存储 |
{.wide}

完整的事务读写示例见 [SQL 对象操作](/docs/s3/tutorial/sql/)。
