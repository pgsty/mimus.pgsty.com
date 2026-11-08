---
title: "为什么做 PostgreSQL 后端"
description: "面向谁，何时优于纠删码存储，以及评估过的替代方案。"
weight: 10
icon: fa-solid fa-lightbulb
---

许多中小型应用已经运行着一套受管或高可用的 PostgreSQL 集群，但同时又需要一个 S3 端点来存放用户附件、头像、导出的 PDF 或 CI 构建产物。单独维护一套分布式对象存储会把系统状态拆成两半：备份、时间点恢复（PITR）、环境克隆和权限管理都要做两遍，且极易在演进中产生漂移。

`pgsilo` 的解决思路是在 **Silo**（PGSTY 维护的 MinIO 分支）中新增一个 PostgreSQL `ObjectLayer` 存储后端，将对象内容、历史版本、桶配置、分段上传进度和 IAM 状态全部存入同一个 PostgreSQL 数据库。

## 来自 `pgs3` 的经验教训 {#lessons-from-pgs3}

在启动 `pgsilo` 之前，PGSTY 先探索了 [`pgs3`](/docs/s3/pgs3/)——一个用 Rust/pgrx 编写、在 PostgreSQL 后台工作进程内直接提供 S3 服务的扩展。`pgs3`（`v0.1.1`）通过了全部 195 项 Ceph `s3-tests` 测试，证明了 S3 版本控制、删除标记、条件写入和分段上传语义完全可以建立在 PostgreSQL 表之上；但同时也暴露了三个结构性代价：

1. **协议层维护成本高昂**：在数据库扩展内从零自研并持续跟进 SigV4 签名变体、`aws-chunked` 流式传输、预签名 URL、POST policy 以及新版 SDK 默认开启的尾部 CRC 校验（`CRC32C`、`CRC64NVME`）占用了绝大部分工程精力。复用 Silo 前端即可直接继承久经考验的 S3 协议实现。
2. **写路径去重拖慢小对象吞吐**：`pgs3` 在写路径上执行基于 SHA-256 的内容寻址去重与引用计数维护，每次小对象写入都伴随额外的哈希索引查找与引用计数行锁竞争。`pgsilo` 取消了内容去重：每个数据分段仅归属单个对象版本或单次上传，删除版本时直接级联删除。
3. **进程隔离与托管数据库兼容性**：编译型 C/Rust 扩展无法安装在受限的云托管 PostgreSQL 上，且跑在数据库进程树内的 HTTP 解析器一旦故障会直接威胁数据库稳定性。`pgsilo` 作为无状态的独立 Go 网关进程运行，数据库侧仅使用标准 SQL 表与 PL/pgSQL 函数（支持 **PostgreSQL 16+**）。

> [!NOTE]
> 2026 年 10 月初版的 PRD 曾将最低版本定为 PostgreSQL 18，但实际落地的 schema 14 表结构与 PL/pgSQL 函数去除了对 PostgreSQL 18 专有 DDL 的依赖，完整支持 **PostgreSQL 16、17 与 18**。

## 目标场景与反模式 {#scenarios}

| 优先级 | 用户与场景 | 为什么适合 `pgsilo` |
| --- | --- | --- |
| P1 | 业务系统（Odoo、ERP、CRM 等） | 发票、附件与业务表行由同一次 `pgBackRest` 备份保护，可原子恢复到同一 PITR 时间点 |
| P1 | 自托管 Supabase 与应用平台 | 将 Supabase Storage 的 S3 后端直接指向现有 PostgreSQL 集群，无需额外部署对象存储磁盘池 |
| P1 | 本地开发与 CI 流水线 | 单个 PostgreSQL 实例同时提供关系表与 S3 服务，测试结束后 `DROP DATABASE` 即可彻底清空 |
| P2 | 私有化与一体机交付 | 在客户仅允许部署标准 PostgreSQL 的环境内提供免磁盘规划的轻量对象存储 |
| P2 | 事务级 SQL + S3 协同工作流 | 在 `Read Committed` SQL 事务内通过 `silo_api` 原子读写对象，并与业务表直接关联查询 |
{.wide}

**不适用场景（请改用 Silo 纠删码模式）：**

- **存放承载该 `pgsilo` 的同一套 PostgreSQL 集群自身的 `pgBackRest` 备份**：这会造成循环依赖，数据库故障时将无法读取备份进行恢复。
- **超大对象（默认上限 `256 MiB`，硬上限 `1 GiB`）**：视频归档、大模型权重、大型 Parquet 数据湖应使用纠删码磁盘模式。
- **高吞吐可观测性后端与 CDN 源站**：Loki、Tempo、Mimir、Thanos 等持续高带宽写入场景或超高并发下载场景。

## Silo PostgreSQL 模式与纠删码模式对比 {#pg-vs-ec}

两种模式编译在同一个 `silo` 二进制中，共享全部 S3 HTTP 路由、SigV4 认证、IAM 引擎与 Web Console：

| 维度 | Silo PostgreSQL 模式（`pgsilo`） | Silo 纠删码模式（Erasure Coding） |
| --- | --- | --- |
| 启动方式 | `SILO_PG_DSN="postgresql://..." silo server` | `silo server /data{1...4}` |
| 建议规模 | 单库 `<= 200 GB`、`<= 1000 万`对象版本、单对象 `<= 256 MiB`（最高 `1 GiB`） | TB 至 PB 级，单对象最高 `5 TiB` |
| 状态存储位置 | 100% 存储在 PostgreSQL 表中（`silo` schema） | 磁盘上的 `xl.meta` 与纠删码数据分片 |
| 独有优势 | 事务级 SQL 接口（`silo_api`）、统一 PITR 备份恢复、网关完全无状态 | 高流式吞吐、多盘纠删码容错、跨站点复制、远端分层 |
| 选型法则 | 当对象需要与关系数据一起备份、回滚或在 SQL 事务中读写时选择 | 当单库对象总量 `> 200 GB` 或持续写入带宽 `> 50 MB/s` 时选择 |
{.wide}

## 容量边界与参数依据 {#capacity-bounds}

- **单库对象数据量（建议 `<= 200 GB`）**：按 `pgBackRest` 常见恢复速度（`200`–`500 MB/s`）计算，200 GB 数据可在 7–17 分钟内完成物理恢复，保证 RTO 可控。
- **对象版本数量（建议 `<= 1000 万`）**：每个版本元数据行加 B-tree 索引约占 `0.6 KB`，1000 万版本约占 6 GB 目录空间，`ListObjectsV2` 与生命周期扫描均可保持在秒级。
- **分段大小（默认 `8 MiB`，可配 `1`–`64 MiB`）**：虽然 PostgreSQL TOAST 单值上限为 1 GB，但读写单个超大 `bytea` 需要在网关和数据库后端分配 2–3 倍对象大小的内存。按 8 MiB 切分后，每个并发请求在网关侧最多只需两个分段缓冲区（`16 MiB`），内存开销与对象总大小解耦，且恰好对齐 AWS CLI 默认的 8 MiB 分片大小。
