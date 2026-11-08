---
title: "设计决策"
description: "ObjectLayer 接缝、数据模型与被否决的方案。"
weight: 20
icon: fa-solid fa-scale-balanced
---

本页汇总 `pgsilo` 的核心架构决策，以及从早期设计稿到最终实现过程中经过验证与修正的关键机制。

## 1. 为什么选择 `ObjectLayer` 接缝 {#objectlayer-seam}

Silo 的代码架构通过 `ObjectLayer` 接口（共 `44` 个方法）将上层 HTTP 路由解析、SigV4 认证与 XML 序列化（`cmd/`）同底层存储解耦。在 `ObjectLayer` 之下，纠删码后端通过磁盘级 `StorageAPI` 读写 Reed-Solomon 编码分片与二进制 `xl.meta` 文件。

`pgsilo` 选择直接实现 `ObjectLayer`（`internal/pgstore` + `cmd/object-api-pg*.go`），而非更底层的 `StorageAPI`：

- 若接在 `StorageAPI` 层，网关仍会运行纠删码引擎并把二进制 `xl.meta` 写入 PostgreSQL，导致无法用 SQL 查询对象元数据，且白白增加 CPU 开销。
- 在 `ObjectLayer` 的 44 个方法中，26 个方法承载核心桶、对象、分段上传与系统文件语义；其余 18 个纠删码专属运维接口（磁盘修复、节点退役、数据再平衡、远端分层）在 PostgreSQL 模式下直接返回 `NotImplemented`。
- Silo 的全局配置、IAM 用户与策略以及桶元数据（`.minio.sys/*`）原本就通过 `ObjectLayer` 读写，因此只需将 `.minio.sys` 路由到 `silo.sys_files` 表，即可零侵入地将控制面状态落入 PostgreSQL。

## 2. 数据模型与 8 MiB `bytea` 分段 {#data-model}

所有桶共享私有 `silo` schema 下的一组核心表（`silo.meta`、`silo.buckets`、`silo.objects`、`silo.object_segments`、`silo.uploads`、`silo.upload_parts`、`silo.sys_files` 及注解与控制面表）：

| 设计取舍 | 原因与收益 |
| --- | --- |
| 所有桶共用一套表，按 `bucket_id` 区分 | 建桶与删桶仅执行普通行级 DML；若采用“每桶一张分区表”，`CREATE TABLE ... PARTITION OF` 会对父表加 `ACCESS EXCLUSIVE` 排他锁，阻塞全库并发读写 |
| 对象键使用 `COLLATE "C"` | S3 规范按 UTF-8 原始字节序排列键名；`C` 排序规则下前缀过滤（`key >= prefix AND key < upper_bound`）可直接走 B-tree 范围扫描 |
| 元数据（`silo.objects`）与数据段（`silo.object_segments`）分表 | `HEAD`、`ListObjectsV2` 与标签修改完全不触碰数据页；数据段表可独立调优 `autovacuum` 参数 |
| 固定大小 `bytea` 分段（默认 `8 MiB`）配合 TOAST `lz4` | 将单请求网关内存控制在 `2 * 分段大小`；PostgreSQL TOAST 对文本/JSON 自动启用 `lz4` 压缩（无 `lz4` 时回退 `pglz`），对不可压缩的图片/PDF 自动按未压缩存储，不影响 `Range` 切片读取性能 |
| 不做内容寻址去重与引用计数 | 每个分段行仅归属单个对象版本或单次上传（`ON DELETE CASCADE`），彻底消除小对象写入时的引用计数行锁热点 |
{.wide}

## 3. 版本排序（`commit_seq`）与锁层次结构 {#state-machine-and-locks}

早期设计草案曾考虑直接用自增主键 `id` 或时间戳 `mod_time` 决定同一对象键的版本先后顺序。但在实现审计中发现：流式 PUT 在开始写入分段前就会预分配 `object_id`，对同一键并发上传的两个请求完全可能按与 `id` 相反的顺序完成提交；而多网关机器时钟也存在微小偏差。

为保证跨网关 S3 写入与 SQL 写入的版本顺序严格可线性化：

- **以 `commit_seq` 作为版本顺序权威来源**：`object_id` 在分段流式写入开始时分配，但决定版本新旧顺序的 `commit_seq` 必须在获取**同键事务级咨询锁（`silo.lock_key`）之后**才分配并标记 `is_latest = true`。删除最新版本时，按剩余版本中 `commit_seq DESC` 最大者提升为最新。
- **固定加锁顺序（防止死锁）**：所有写入事务严格遵循由粗到细的锁顺序：
  1. **桶行锁**：普通写入、分片上传、对象删除对桶行加 `FOR SHARE`；删桶或修改桶配置加 `FOR UPDATE`。
  2. **上传行锁**（仅分段上传）：`UploadPart` 加 `FOR SHARE`；`CompleteMultipartUpload` 与 `AbortMultipartUpload` 加 `FOR UPDATE`。
  3. **分片级咨询锁**（仅 `UploadPart`）：串行化同一 `(upload_id, part_no)` 的并发重传。
  4. **对象键事务级咨询锁**：`pg_advisory_xact_lock(1936288879, hashtext(bucket_id || '/' || key))`，仅在流式数据写完后的最終元数据发布与条件检查（`If-Match` / `If-None-Match`）阶段持有。
- **S3 与 SQL 共用状态机**：Go 网关与 `silo_api` 公有 SQL 函数调用同一组底层 PL/pgSQL 状态转换函数（`silo.commit_version`、`silo.delete_version`、`silo.complete_upload`），从根源上杜绝两套实现语义漂移。

## 4. 读取快照、`CopyObject` 双连接预留与空桶删除 {#reads-copy-deletebucket}

- **快照隔离读取**：多段对象 `GET` 与 `SelectObjectContent` 在查询 `silo.objects` 元数据**之前**即开启 `REPEATABLE READ READ ONLY` 只读事务。即使读取中途其他客户端覆盖或删除了该对象，当前读取流仍能从一致快照读完旧版本，绝不会把新旧两代字节拼接在一起。
- **`CopyObject` 双连接原子预留**：服务端复制需要一边持有源对象的只读快照，一边开启目标写入事务。为防止高并发 `CopyObject` 占满全部源连接后在等待目标连接时发生自死锁，数据池采用 FIFO 加权信号量，在打开源快照前**原子预留 2 个数据池连接**（这也是配置要求数据池连接数至少为 `2` 的原因）。
- **借出连接时的存活探针**：`pgxpool` 默认仅对空闲超过 1 秒的连接发送 ping，若 PostgreSQL 在 1 秒内快速重启，池中刚使用过的失效连接会导致首个 S3 `GET` 返回 HTTP 500。`pgsilo` 在每次从连接池借出连接时强制执行受 `SILO_PG_ACQUIRE_TIMEOUT` 约束的存活检查。
- **含未完成分段上传的空桶删除语义**：经对标 AWS S3 通用桶规范与 Silo 纠删码行为，`DeleteBucket` 在持有桶行 `FOR UPDATE` 锁后，仅当桶内存在**已发布的对象版本或删除标记**时返回 HTTP 409 `BucketNotEmpty`；若无已发布对象，则在同一事务内级联清理该桶残留的未完成分段上传（`uploads` / `upload_parts`）。

## 5. 被否决的替代方案 {#rejected-alternatives}

| 替代方案 | 否决原因 |
| --- | --- |
| 在 `StorageAPI`（磁盘层）接入 PostgreSQL | 仍需运行纠删码计算并存储二进制 `xl.meta`，无法用 SQL 查询对象元数据，且平白增加开销 |
| 每个对象用单个不分段的 `bytea` 列存储 | 读写时网关与 PostgreSQL 后端都必须将整个对象（最高 256 MiB–1 GiB）装入内存，且分段上传合并时必须重写拼接全部字节 |
| PostgreSQL 大对象（`pg_largeobject`） | 存储在实例级系统目录中，难以按桶隔离权限，需要额外运行 `vacuumlo` 清理孤儿对象，且对逻辑导出不友好 |
| 大对象外置到本地文件系统、数据库只存元数据 | 破坏了统一 `pgBackRest` 备份、时间点恢复（PITR）与无状态网关切换，违背项目初衷 |
| 每个桶创建一张独立表或分区（`PARTITION OF`） | `CREATE TABLE ... PARTITION OF` 会对父表加 `ACCESS EXCLUSIVE` 锁，建删桶时会阻塞全库所有读写请求 |
| 内容寻址去重与引用计数 | 写路径多出哈希索引查找与引用计数行锁争用（已在 `pgs3` 中证实会拖慢小对象写入） |
| 编写编译型 C 或 Rust 数据库扩展 | 无法在受限的托管 PostgreSQL 上安装；标准 SQL + PL/pgSQL 已足以表达全部状态机语义 |
{.wide}
