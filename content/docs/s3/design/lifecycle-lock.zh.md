---
title: "生命周期与对象锁定"
description: "生命周期规则与保留期如何在租约下运行。"
weight: 60
icon: fa-solid fa-hourglass-half
---

> [!NOTE]
> 对象锁定（`GOVERNANCE` / `COMPLIANCE` 保留期与法务保留 `legal hold`）以及桶生命周期规则（版本过期、孤立删除标记清理与未完成分段上传中止）在 MVP 版本中属于**预览（Preview）**功能。

在 Silo 的纠删码后端中，生命周期过期清理与对象锁定检查依赖分布式磁盘扫描器（`NSScanner`）、内存过期队列以及 HTTP 处理器层的前置检查。若在共享 PostgreSQL 后端上直接照搬这套路径，会遇到四个严重缺陷：

1. **批量删除（`DeleteObjects`）的检查与执行竞态（TOCTOU）**：原处理器在进入存储层删除循环之前先做一次保留期预检，预检通过后到实际删除数据行之间存在时间窗口，并发请求若在此期间开启法务保留或延长保留期就会被绕过。
2. **`Evaluator.Eval` 的无界版本切片内存占用**：上游生命周期求值器要求一次性传入同一对象键的全部历史版本切片，当单个键积累大量历史版本时会耗尽网关内存。
3. **精确键全版本删除与前缀子树删除的语义冲突**：纠删码生命周期的 `DeleteAll` 动作通过传入 `DeletePrefix=true, DeletePrefixObject=true` 表示删除精确键名的全部版本；若底层简单按前缀子树删除，会误删同名目录下的子对象（如 `foo/child`）。
4. **`AbortIncompleteMultipartUpload` 规则字段缺失**：上游规则结构原本未打通按桶、前缀与发起时间匹配的 `AbortIncompleteMultipartUpload` 规则求值，仅靠全局固定 24 小时定时器清理。

本页说明 `pgsilo` 如何在 PostgreSQL 内部实现权威的对象锁定约束与带 epoch 隔离（fencing）的生命周期执行器。

## 1. 数据库状态机内的权威对象锁定检查 {#object-lock-state-machine}

`pgsilo` 不将非结构化的 `user_defined` JSON 映射作为对象锁定的事实源，而是在 `silo.objects` 表上维护规范化列（`retention_mode`、`retain_until`、`legal_hold`），并在 `silo.buckets` 表上维护桶默认保留策略（每次更新 `.metadata.bin` 时在桶行 `FOR UPDATE` 事务内原子同步）：

- **统一以数据库 UTC 时钟判定到期**：所有保留期到期检查均在获取同键锁后使用 PostgreSQL 的 `clock_timestamp()` 比对 `retain_until`，确保多台 S3 网关、`silo_api` SQL 调用与后台生命周期工作器使用同一个权威时钟。
- **所有变更路径汇入同一检查逻辑**：
  - **单对象 `DeleteObject` 与批量 `DeleteObjects`**：每个对象的物理版本删除都在同键事务级咨询锁（`silo.lock_key`）内部重新读取并校验该版本的 `retention_mode`、`retain_until` 与 `legal_hold`，彻底消除预检与删除之间的 TOCTOU 窗口。
  - **`PutObjectMetadata`（`?retention` / `?legal-hold`）**：在同键锁内对目标版本原地原子更新保留期或法务保留状态，不产生新版本、不改变 ETag。未到期的 `COMPLIANCE` 合规保留期禁止缩短或降级为 `GOVERNANCE`（即使是 S3 根账号也会被拒绝）。
  - **治理模式绕过（Governance Bypass）**：要求请求同时携带 `x-amz-bypass-governance-retention: true` 请求头并通过针对该键/版本的 `s3:BypassGovernanceRetention` 授权校验（`iam_and_pg` 模式下还需桶 ACL 关系的 `UPDATE` 权限）。治理模式绕过绝不能绕过 `COMPLIANCE` 保留期或处于开启状态的 `legal_hold`。
  - **SQL `silo_api` 无缝受控**：`silo_api.put_object` 与 `copy_object` 在写入对象锁桶时自动继承桶默认保留期；`silo_api.delete_object` 严格拦截受保护版本的删除，且不提供任何治理绕过参数。
  - **禁止强制删桶**：只要桶启用了对象锁定（即使当前桶为空），携带 `x-minio-force-delete` 的强制删桶请求一律返回 HTTP `405` 拒绝。

## 2. 流式游标生命周期扫描与重验证执行 {#lifecycle-scanner}

可写的 `pgsilo` 网关不再启动纠删码的 `NSScanner`，而是运行专为 PostgreSQL 设计的生命周期工作器，完整支持四类到期动作（远端存储分层 `Transition` 与 `RestoreObject` 在保存配置时即明确拒绝）：

1. **当前版本过期（`Expiration`，支持 `Days` 或 `Date`）**：对未开启版本控制的桶物理删除当前对象；对开启版本控制的桶插入一条删除标记（若当前最新已是删除标记则幂等跳过，绝不重复堆积标记）；对挂起版本的桶按 `null` 版本规则处理。
2. **历史非当前版本过期（`NoncurrentVersionExpiration`）**：严格按**后继版本创建时间（`noncurrent_since`）**而非旧版本自身的 `mod_time` 计算成为非当前版本的天数，并在满足保留最新的 `NewerNoncurrentVersions` 个非当前版本的前提下物理删除超期历史版本。
3. **孤立过期删除标记清理（`ExpiredObjectDeleteMarker`）**：当某个键名下仅剩唯一的删除标记且无任何其他历史版本时，清理该删除标记。
4. **未完成分段上传中止（`AbortIncompleteMultipartUpload`）**：按规则前缀（prefix）与上传发起时间（`initiated`）匹配 `silo.uploads` 中超期的未完成上传，原子中止并级联清理已上传的分片与数据段。

为保证内存开销有界，扫描器采用基于 B-tree 索引的 **keyset 游标分页**（对象表按 `(key COLLATE "C", commit_seq)`，分段上传按 `(key, initiated, upload_id)`），且仅扫描元数据列——绝不读取或解密 SSE-C / SSE-S3 对象正文（对象大小过滤条件基于明文逻辑大小 `actual_size`）。

在真正执行任何删除或写入删除标记前，工作器会先获取目标键锁（`silo.lock_key`），在锁内重新读取当前版本链、桶生命周期配置代际以及对象锁定状态。如果扫描之后发生了并发的新 `PUT`、标签修改、新增法务保留或规则变更，过期候选会自动降级为安全的空操作（no-op）。

## 3. 多网关维护租约与 Epoch 脑裂隔离 {#lease-fencing}

当多台可写网关同时连接同一个 PostgreSQL 主库时，同一时刻只能由一台网关执行后台生命周期清理与孤立注解回收；且一旦原 leader 发生网络分区或进程假死，绝不能允许它在其他网关接管租约后继续提交旧批次的删除事务。

`pgsilo` 通过数据库租约表与 `silo.TryLifecycleLock` 实现短事务租约与 **epoch 隔离（fencing）**，避免长期占用协调池连接：

- **短事务租约获取与续租**：连接主库的可写网关定期在短事务中依据数据库时钟申请或续租维护租约。每当另一台网关接管已过期的租约时，数据库租约行上的单调递增 **`epoch`** 计数器就会加一。
- **删除批次内的事务级 Epoch 校验**：工作器每执行一批生命周期删除或孤立注解物理清理时，都会在同一个数据库事务内对租约行加 `FOR SHARE` 锁，校验 `(owner_id, epoch)` 与自身持有的租约完全一致且未过期后，再执行对象变更并提交。如果新 leader 已经接管并递增了 `epoch`，旧 leader 的在途批次会在提交前被数据库锁与 epoch 校验直接拦截回滚。
- **备库与只读网关隔离**：显式只读网关（`SILO_PG_READ_ONLY=on`）或连接恢复中备库（`pg_is_in_recovery() = true`）的网关绝不参与维护租约竞争。当前租约归属与错误计数通过 `/minio/metrics/v3/pg` 的 `minio_pg_lifecycle_leader` 与 `minio_pg_lifecycle_errors_total` 指标对外暴露。
