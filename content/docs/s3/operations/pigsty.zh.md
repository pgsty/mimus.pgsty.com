---
title: "用 Pigsty 部署"
description: "Pigsty 中带 PostgreSQL 后端的 Silo 角色及其状态。"
weight: 70
icon: fa-solid fa-cubes
---

> [!IMPORTANT]
> Pigsty `minio` Ansible 角色中的 `minio_backend: postgres` 分支目前固定在**尚未公开发布**的协同提交（`5633285b2b8d40321e458026abe2656944674ed3`），且依赖尚未公开发布的 `silo` DEB/RPM 安装包（`MVP 开发中`）。已公开发布的 Pigsty 版本暂不包含此后端分支。

配套 Pigsty 的 `minio` 角色在 `minio.yml` 中新增了 `minio_backend: postgres` 分支，用于部署连接现有 PostgreSQL 数据库的 `silo` systemd 服务，且不继承传统纠删码磁盘参数或本地挂载目录。

## 职责边界与前置条件 {#scope-and-prerequisites}

- 该角色仅负责部署无状态 `silo` 网关；**不会**自动创建 PostgreSQL 集群、数据库所有者（`silo_owner`）或 `silo` 数据库，也不负责配置数据库备份。执行 playbook 前请先完成[安装：准备 PostgreSQL 数据库](/docs/s3/operations/install/#prepare-database)。
- `minio_pg_dsn` 必须为单主机 `postgresql://` URI，显式指定用户名、数据库名、`sslmode=verify-full`，且 `sslrootcert` 必须与 `minio_pg_ca_file`（位于 `/etc/silo/` 下）一致。角色会拒绝多主机后备 URI 以及覆盖连接身份的查询参数。
- 网关使用的 S3 TLS 证书必须在 IP SAN 中包含 `127.0.0.1`：角色在启动服务后会严格校验 TLS 并探测 `https://127.0.0.1:9000/minio/health/cluster`（可写网关）或 `/minio/health/cluster/read`（只读网关）。

## 双网关配置清单示例 {#example-inventory}

将敏感凭据（`vault_silo_root_user`、`vault_silo_root_password` 及密码已 URL 编码的 `vault_silo_pg_dsn`）保存在加密的 Ansible Vault 文件（`vault.yml`）中，并在 `inventory.yml` 中定义双节点 `silo_pg` 组：

```yaml
all:
  children:
    silo_pg:
      hosts:
        10.10.10.11: { minio_seq: 1 }
        10.10.10.12: { minio_seq: 2 }
      vars:
        minio_cluster: silo-pg
        minio_type: silo
        minio_backend: postgres
        minio_https: true
        minio_domain: s3.example.net
        minio_access_key: "{{ vault_silo_root_user }}"
        minio_secret_key: "{{ vault_silo_root_password }}"
        minio_pg_dsn: "{{ vault_silo_pg_dsn }}"
        minio_pg_ca_src: /srv/pgsilo-pki/postgres-ca.crt
        minio_pg_ca_file: /etc/silo/postgres-ca.crt
        minio_pg_max_conns: 32
        minio_pg_control_conns: 4
        minio_pg_coord_conns: 2
        minio_pg_acquire_timeout: 5s
        minio_pg_request_timeout: 15m
        minio_pg_segment_size: 8MiB
        minio_pg_max_object_size: 256MiB
        minio_pg_package_src: /srv/artifacts/silo_<version>_<arch>.deb
        minio_pg_package_sha256: REPLACE_WITH_PACKAGE_SHA256
        minio_pg_binary_sha256: REPLACE_WITH_BINARY_SHA256
        minio_extra_vars: |
          MINIO_REGION=us-east-1
        minio_buckets: []
        minio_users: []
```

将 `minio_buckets: []` 与 `minio_users: []` 设为空列表可跳过 Pigsty 默认的 `pgbackrest` 备份桶与备份用户初始化——切勿将 PostgreSQL 备份存放在依赖该数据库运行的同一 `pgsilo` 服务中。

首次部署时，先单独对首台可写网关执行 playbook（`-l 10.10.10.11 -e minio_provision=false`）以完成数据库 schema 初始化，确认健康后再对整个组运行：

```bash
ansible-playbook -i inventory.yml -l 10.10.10.11 --ask-vault-pass \
  -e minio_provision=false -e @vault.yml minio.yml

ansible-playbook -i inventory.yml -l silo_pg --ask-vault-pass \
  -e @vault.yml minio.yml
```

## 角色配置行为汇总 {#role-behavior}

| 配置项 | `minio_backend: postgres` 分支行为 |
| --- | --- |
| 软件包与二进制校验 | 从控制机复制 `minio_pg_package_src` 指定的 `.deb`/`.rpm`，先校验 `minio_pg_package_sha256`，安装后再独立核对 `/usr/bin/silo` 的 `minio_pg_binary_sha256` |
| 系统运行账号 | 默认使用 `minio:minio` 运行服务（手工 DEB 教程使用 `silo:silo`） |
| 服务单元与环境文件 | 写入 `/etc/systemd/system/silo.service` 与 `/etc/default/silo`（属主 `root:minio`，权限 `0640`），任务全程隐藏敏感输出 |
| TLS 证书路径 | S3 证书 `public.crt` 与 `private.key` 存放在 `/home/<minio_user>/.minio/certs/`，PostgreSQL CA 存放在 `/etc/silo/postgres-ca.crt` |
| 只读热备网关 | 在备库网关主机上设置 `minio_pg_read_only: true` 会启用 `SILO_PG_READ_ONLY=on`，跳过桶/用户初始化并改用 `/minio/health/cluster/read` 探针 |
| 监控与仪表盘 | 模板默认设置 `MINIO_PROMETHEUS_AUTH_TYPE=public`，并提供 `files/grafana/minio/silo-pg.json` 面板；生产环境请限制指标抓取网段或改配 `jwt` 认证 |
{.wide}

注意：直接跨节点滚动运行 `minio.yml` 不能替代跨 schema 升级所需的停写协调步骤；当 `schema_version` 变更时，必须遵循[升级](/docs/s3/operations/upgrade/)流程。
