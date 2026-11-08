---
title: "pgs3：进程内 S3"
description: "在 PostgreSQL 后台进程里直接提供 S3 的替代方案，与 pgsilo 的对比。"
weight: 75
icon: fa-solid fa-microchip
---

[`pgs3`](https://github.com/pgsty/pgs3) 是使用 Rust 与 `pgrx`（`0.19.2`）编写的另一套 PostgreSQL S3 实现，采用 Apache-2.0 许可证。与在数据库外部运行 Go 网关的 `pgsilo` 不同，`pgs3` 通过 `shared_preload_libraries` 加载到 PostgreSQL 进程内，由后台工作进程（background worker）直接监听并处理路径风格的 S3 HTTP 请求。

> [!NOTE]
> `pgs3` 目前处于**早期 alpha** 阶段（`v0.1.1`，提交 `d841238`，2026-09-03）。其功能测试与 Ceph 兼容性套件已全部通过，但小对象延迟/吞吐以及 10 万对象桶克隆（Fork）耗时未达到项目的发布门槛。Mimus 将 `pgsilo` 作为主要 S3 方案撰写文档，本页仅对 `pgs3` 作概要介绍与方案对比。

## pgs3 的工作方式 {#how-it-works}

`pgs3` 在 PostgreSQL 服务端进程内部将协议解析与存储语义拆分为两层：

1. **PostgreSQL 后台工作进程（Rust）**：持有 HTTP 监听器（`pgs3.listen_addr`、`pgs3.port`、`pgs3.workers`），校验 SigV4 请求头与预签名 URL，解析 `aws-chunked` 流式请求体，并在短事务中通过 SPI 调用 SQL 函数。
2. **SQL 语义层**：在表与函数中定义桶、永久版本化的对象、删除标记、分片上传、内容寻址的规范化数据块（`pgs3.blob`）以及分块区间（`blob_extent`）。

由于相同内容指向同一行规范化数据块，`CopyObject`、历史版本恢复（`Restore`）以及仅复制元数据的桶克隆（`Fork`）都通过引用计数共享底层字节，无需复制对象正文。S3 访问密钥映射到非特权 PostgreSQL 角色，由行级安全策略（RLS）在数据库内部执行多租户隔离。

## pgs3 与 pgsilo 的对比 {#comparison}

`pgsilo` 的产品需求文档在选定外部无状态 Silo 网关（`ObjectLayer`）之前，曾评估过进程内后台进程与内容去重模型。两种方案在架构上做出了相反的权衡：

| 维度 | `pgsilo`（Silo PostgreSQL 后端） | `pgs3`（Rust/pgrx 扩展） |
| --- | --- | --- |
| 状态 | **MVP 开发中**（`feat/pg-backend` @ `1d387725c`，schema 14） | **研究验证 / 早期 alpha**（[`v0.1.1`](https://github.com/pgsty/pgs3/releases/tag/v0.1.1)，`d841238`） |
| 许可证 | AGPL-3.0-or-later | Apache-2.0 |
| 进程模型 | 数据库外部的无状态 Go 网关（`silo server`），通过 `pgx` 连接池访问数据库 | 数据库进程内的 PostgreSQL 后台工作进程（`shared_preload_libraries = 'pgs3'`） |
| PostgreSQL 版本 | 原生 PostgreSQL 16–18（数据库主机无需安装 C/Rust 扩展二进制） | PostgreSQL 17 与 18（16 为尽力支持）；必须在数据库主机安装 `pgs3` 扩展 |
| 寻址方式与 TLS | 同时支持路径风格与虚拟主机风格；网关原生终止 TLS | 仅支持路径风格；仅监听明文 HTTP（需由外部反向代理终止 TLS） |
| 认证与授权 | S3 IAM 用户、组、策略、服务账号、Basic AssumeRole STS，可选叠加 `IAM AND PostgreSQL 原生授权` | SigV4 访问密钥映射为 PostgreSQL 角色；依赖 PostgreSQL `GRANT` 与默认拒绝的 RLS（无 IAM 策略语言与 STS） |
| 对象存储模型 | 每个版本独立的 `bytea` 分段（默认 8 MiB）；不做跨对象内容去重 | 内容寻址的规范化数据块（`pgs3.blob`）与分块区间，按引用计数去重 |
| 加密、生命周期、对象锁与配额 | 支持 SSE-C 与静态密钥 SSE-S3；预览支持生命周期、对象锁定与桶硬配额 | 未实现 |
| 协议扩展 | 对象注解（`?annotation`）、ZIP 成员提取（`x-minio-extract`）、强制删桶、`silo_api` SQL 函数 | SQL 历史版本恢复（`Restore`）与仅复制元数据的桶克隆（`Fork`） |
| 故障与资源隔离 | 网关 CPU 与内存同 PostgreSQL 隔离；单个网关默认将并发限制在 32 个连接以内 | 后台工作进程与 PostgreSQL 实例共享 CPU、内存、I/O 与连接槽位 |
{.wide}

## 当前状态与验证结果（v0.1.1） {#status}

在 [`v0.1.1`](https://github.com/pgsty/pgs3/releases/tag/v0.1.1) 基线（2026-08-31，运行于 18 核 Apple M5 Max 的 Docker Desktop `arm64` 环境，PostgreSQL 17.10 与 18，`fsync=on`、`synchronous_commit=on`，16 个 worker，默认分块 4 MiB）中：

- **已通过的门槛**：
  - PostgreSQL 17 与 18 的 SQL 语义、打包运行时以及 `0.1.0 -> 0.1.1` 扩展升级。
  - PostgreSQL 17 与 18 客户端矩阵：AWS CLI（`s3` 与 `s3api`）、`boto3`、`rclone`、DuckDB `httpfs` 以及特权容器下的 `s3fs` FUSE 挂载（含 100 MiB、13 分片上传校验）。
  - 选定的 Ceph `s3-tests` 兼容性套件：**195/195 全部通过**（从 209 个候选用例中排除 14 个有明确契约依据的不适用项）。
  - 崩溃恢复（`SIGKILL`）、待回收数据块 GC、在线 `SIGHUP` 配置重载、热备库 `GET`/`LIST` 与写入拒绝，以及确定性畸形请求模糊测试套件。
  - 8 MiB 分阶段 `PUT` 吞吐（**167.894 MiB/s**，p50 47.40 ms，门槛 ≥ 150 MiB/s）以及 10 万对象 `LIST` / 带分隔符 `LIST`（**2.358 ms** / **9.487 ms**，门槛 < 5 ms / < 10 ms）。
- **未通过的性能门槛**：
  - **小对象 `GET`（Gate 12）**：p50 最高 **3.342 ms**（门槛 < 0.5 ms），16 KiB 下最低吞吐 **3,989.933 ops/s**（门槛 ≥ 30,000 ops/s）。内容寻址去重使每次小对象读取都需要额外通过索引查找 `pgs3.blob`。
  - **小对象 `PUT`（Gate 13）**：4 KiB 下最低吞吐 **1,555.986 ops/s**（门槛 ≥ 5,000 ops/s）。
  - **10 万对象桶克隆 `Fork`（Gate 16）**：在最终基准镜像上耗时 **1,944.071 ms**（门槛 < 1,000 ms），因批量更新引用计数产生 154,178,689 字节 WAL。

## 明确排除的范围与限制 {#limitations}

- **无内置 TLS 与虚拟主机寻址**：`pgs3` 仅监听明文 HTTP，且每个端点固定服务一个目标数据库（`pgs3.target_database`）。生产部署必须在外部反向代理（如 `nginx`、`HAProxy`）终止 TLS，并原样保留参与签名的请求路径与请求头。
- **无 IAM 策略语言、ACL、生命周期或服务端加密**：访问控制完全依赖 PostgreSQL 角色、权限授予与 RLS。由于 SigV4 验签需要还原密钥，访问密钥以可逆形式保存在数据库目录表中，备份文件必须视同包含凭据的敏感数据加以加密保护。
- **整对象 `GET` 内存缓冲**：当前整对象 `GET` 会先在单个 SQL `bytea` 与 Rust `Vec` 中拼出完整响应，再写回套接字。在实现流式响应之前，实际部署应将对象大小限制在远低于 5 GiB HTTP 解析上限的范围内。
- **复合校验和**：已完整实现并持久化 SHA-256 `COMPOSITE` 分片校验和；CRC32 等非 SHA 分片算法会校验单个分片的校验和，但不会校验或保存最终的复合校验和。

源码、构建说明与设计决策记录（`D001`–`D027`）见 [github.com/pgsty/pgs3](https://github.com/pgsty/pgs3)。
