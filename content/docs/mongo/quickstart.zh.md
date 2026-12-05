---
title: "用 Pigsty 试用"
description: "用 Pigsty 的 mongo 模板部署带 DocumentDB 扩展的 PostgreSQL 18 与无状态 FerretDB 网关。"
weight: 20
icon: fa-solid fa-rocket
---

Mimus 目前尚未内置 MongoDB 端点（状态：**规划中**）。由于 DocumentDB 与 FerretDB 可直接在未打补丁的原生 PostgreSQL 16–18 上运行，现在即可通过 [Pigsty](https://pigsty.cc/docs/conf/mongo/) 的 `mongo` 配置模板（Pigsty v4.5.0 为 `conf/mongo.yml`，开发分支为 `conf/fork/mongo.yml`）部署并试用整套方案。

## 单节点部署 {#single-node}

默认的 `mongo` 模板在单节点（`10.10.10.10`）上部署 PostgreSQL 18、`documentdb` 扩展栈与本机 FerretDB 容器：

1. 使用 `mongo` 模板生成配置并部署 PostgreSQL 集群，随后在 `pg-meta` 节点上安装 Docker 并启动 `ferretdb` 应用容器：

   ```bash
   ./configure -c mongo
   ./deploy.yml
   ./docker.yml -l pg-meta
   ./app.yml -l pg-meta
   ```

2. 使用 `mongosh` 或任意兼容 MongoDB 线协议的客户端驱动，以模板创建的后端数据库账号连接本机回环地址的 `27017` 端口：

   ```bash
   mongosh 'mongodb://mongod:<password>@127.0.0.1:27017/'
   ```
{.steps}

## 模板配置说明 {#configuration}

在 PostgreSQL 侧（`pg_version: 18`），`mongo` 模板声明了供网关使用的后端超级用户 `mongod`，设置 `cron.database_name: postgres`，预加载 DocumentDB 与 `pg_cron` 共享库，并在 `postgres` 数据库中安装依赖扩展：

```yaml
pg_version: 18
pg_users:
  - { name: mongod, password: <password>, superuser: true }
pg_databases:
  - { name: postgres, extensions: [ documentdb, postgis, vector, pg_cron, rum ] }
pg_parameters:
  cron.database_name: postgres
pg_extensions: [ documentdb, postgis, pgvector, pg_cron, rum ]
pg_libs: 'pg_documentdb, pg_documentdb_core, pg_documentdb_extended_rum, pg_cron, pg_stat_statements, auto_explain'
```

在网关侧，Pigsty 通过 `apps.ferretdb.conf` 以无状态 Docker 应用的形式部署 FerretDB（`ghcr.io/ferretdb/ferretdb:2.7.0`）。容器通过 `host.docker.internal` 连接本机 `5436` 主库直连服务端口：

```yaml
docker_enabled: true
app: ferretdb
apps:
  ferretdb:
    conf:
      FERRETDB_IMAGE: ghcr.io/ferretdb/ferretdb:2.7.0
      FERRETDB_POSTGRESQL_URL: 'postgres://mongod:<password>@host.docker.internal:5436/postgres?pool_min_conns=1&pool_max_conns=20'
      FERRETDB_BIND_ADDR: 127.0.0.1
      FERRETDB_PORT: 27017
      FERRETDB_LISTEN_ADDR: ':27017'
      FERRETDB_AUTH: true
      FERRETDB_TELEMETRY: disabled
```

## 三节点高可用拓扑 {#ha-topology}

由于 FerretDB 完全无状态，高可用部署直接复用标准 PostgreSQL 的 Patroni + etcd 集群拓扑（模板中的 `pg-mongo` 示例）：

1. 三个 PostgreSQL 节点（`10.10.10.11`–`10.10.10.13`）各自运行一个绑定在 `{{ inventory_hostname }}:27018` 的 FerretDB 容器，并通过本机 `5436` 端口路由到当前主库。
2. HAProxy 对三个网关容器的 `27018` 端口执行 TCP 健康检查（`option tcp-check`），并通过浮动 VIP `10.10.10.4:27017`（`mongo.pigsty`）统一暴露 `27017` 端口。
3. PostgreSQL 主从故障转移由 Patroni 与 etcd 负责；生产环境配合共享的 [Silo](https://silo.pgsty.com/) 或外部 S3 兼容 pgBackRest 备份仓库，即可在主库切换后保留完整的备份历史。

取消模板中 `pg-mongo` 集群及另外两个 etcd 节点的注释后，按以下步骤部署：

```bash
./configure -c fork/mongo
./deploy.yml
./docker.yml -l pg-mongo
./app.yml -l pg-mongo
mongosh 'mongodb://mongod:<password>@10.10.10.4:27017/'
```

## DocumentDB 1.2 的备份范围 {#backup}

用 PostgreSQL 19 备份安装了 DocumentDB 1.2 和 pg_cron 1.6.8 的数据库时，若打算让新库重新生成默认任务，并且无需保留用户任务、改过的调度时间或启停状态、原任务编号和执行历史，可以在备份端使用：

```sh
pg_dump -Fc -N cron -d doclab -f doclab.dump
```

该选项排除整个 cron 模式，包括其他扩展在其中登记的任务。如果希望一份归档留作多种用途，可在备份时省略 `-N cron`，保留完整的自定义格式归档。只在接受默认任务的新目标上执行 `pg_restore --exit-on-error -N cron -d doclab doclab.dump`。其他恢复仍能使用归档中的任务和历史。需要迁移调度状态时保留这部分数据，选用经过恢复验证的流程。仅排除 `cron.job` 会留下引用旧编号的运行历史。

原版 DocumentDB 1.2 的 PG 逻辑归档可能含有文档底表，却缺少把集合名映射到物理表的目录。即使 `pg_restore` 成功退出，集合也可能读回零条文档。需要保全整套文档数据时，使用已经演练过的同版本物理备份，并在独立恢复实例中按原集合名查询已知文档、核对索引。保存业务文档的 `documentdb_data` 应包含在文档备份范围内。

## 运维注意事项 {#notes}

- **默认仅监听本机回环地址**：单节点模式下 `FERRETDB_BIND_ADDR` 默认为 `127.0.0.1`，不会将 `27017` 端口暴露到外部网络；确需远程客户端直连时再显式修改该变量。
- **安全边界在 PostgreSQL**：`FERRETDB_AUTH: true` 通过 PostgreSQL 校验用户口令，但 FerretDB 尚未实现 MongoDB 角色授权语义。生产部署前请修改默认口令并收紧 `pg_hba.conf`。
- **客户端 TLS**：模板默认未开启客户端侧 MongoDB TLS；在将 `27017` 端口暴露到不可信网络前，必须配置证书与 `FERRETDB_LISTEN_TLS*` 变量。
- **升级后冒烟验证**：FerretDB 发行版会指定配套的 DocumentDB 版本，而软件源可能提供更新的兼容 `documentdb` 软件包。任一组件升级后，都应重新执行一次带身份验证的 CRUD 冒烟测试。
