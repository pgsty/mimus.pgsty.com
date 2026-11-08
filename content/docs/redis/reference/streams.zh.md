---
title: "Streams 与消费者组"
description: "XADD、XREAD、消费者组、待确认条目与确认。"
weight: 60
icon: fa-solid fa-water
---

Redis Stream 按两段式标识符（`毫秒时间戳-序号`）有序存储追加日志条目，每条记录包含一组有序的二进制字段—值对。消费者组支持多个消费者分担流数据的处理，在待确认列表（PEL）中跟踪未确认条目，并在消费者停滞时转交任务。

将 SQL 业务表与 Redis Streams 结合的完整事务示例见[事务发件箱教程](/docs/redis/tutorial/outbox/)。

## 条目、ID 与裁剪 {#entries}

- **完整 128 位 ID 范围：** Stream ID 由毫秒时间与序列号两个无符号 64 位整数（`ms-seq`）组成，`pgredis` 在 `redis._stream` 表中完整保留两段 `uint64` 的取值范围。
- **条目载荷保真：** 字段与值保留插入时的原始顺序，允许同一条目内出现重复字段名，并支持包含 `NUL` 在内的任意二进制字节。
- **写入、读取与裁剪命令：** 使用 `XADD` 追加条目（支持 `NOMKSTREAM`、`MAXLEN`、`MINID`），使用 `XRANGE` 与 `XREVRANGE` 按区间读取（支持 `-`、`+`、`(<id>` 开区间与 `COUNT`），使用 `XLEN` 查询条目总数，使用 `XDEL` 或 `XTRIM` 删除条目。
- **近似裁剪与 `XSETID`：** 近似裁剪（`MAXLEN ~` 或 `MINID ~`）遵循由 `stream-node-max-entries` 与 `stream-node-max-bytes` 控制的内部节点边界，因此可能保留比请求阈值更多的条目。`XSETID` 仅更新 Stream 元数据（`last_generated_id`、`entries_added`、`max_deleted_entry_id`），不会新增条目，也不会唤醒阻塞等待中的读取方。

## 消费者组与待确认列表 {#groups}

- **消费组生命周期：** `XGROUP CREATE`（支持 `MKSTREAM`、`ENTRIESREAD`）、`XGROUP SETID`、`XGROUP DESTROY`、`XGROUP CREATECONSUMER` 与 `XGROUP DELCONSUMER` 在 `redis._stream_group` 表中维护消费组状态。
- **读取与确认：** `XREADGROUP GROUP <group> <consumer> ... STREAMS <key> >` 投递新条目，并在未指定 `NOACK` 时将其记入 `redis._stream_pel` 待确认列表；消费者处理完毕后调用 `XACK` 将条目从 PEL 中移除。
- **查询与转交超时任务：** `XPENDING` 支持按 ID 区间、空闲时长（`IDLE`）与消费者查询未确认条目；`XCLAIM` 与 `XAUTOCLAIM` 将待处理条目转交给其他消费者并递增投递计数。
- **PEL 中已删除条目的表现：** 若某条目仍在 `redis._stream_pel` 中等待确认但已被 `XDEL` 删除，后续针对历史待确认消息的 `XREADGROUP`（`0`）或 `XCLAIM` 会为该 ID 返回空消息体，与 Redis 7.2.4 一致。`v0.1.0-rc1` 的已知缺口：`XINFO GROUPS` 的 `lag` 字段按流长度计算而未扣减 `XDEL` 删除项，`XAUTOCLAIM` 在队列排空时的游标格式与参考测试存在 1 项断言差异（`unit/type/stream-cgroups` 通过 `99/101`；见[状态](/docs/redis/status/#known-issues)）。

## 阻塞读取 {#blocking}

- **RESP 客户端连接：** `XREAD BLOCK <ms>` 与 `XREADGROUP BLOCK <ms>` 可挂起等待新提交的 `XADD` 条目。在 `MULTI`/`EXEC` 队列内部，`BLOCK` 选项退化为非阻塞即时读取；外部正在阻塞等待的客户端会在整个 `EXEC` 队列或 SQL 事务提交后收到唤醒结果。
- **SQL 事务：** 普通 `redis.command` 调用不会在等待数据时提交调用方事务；SQL 应用需跨事务调用 [`redis.blocking_begin`、`redis.blocking_poll` 与 `redis.blocking_cancel`](/docs/redis/reference/sql/#sessions)。
- **重启与恢复行为：** Stream 条目、消费组游标（`last_delivered_id`）及 PEL 待确认记录均持久化在 PostgreSQL WAL 中，可在数据库重启及 `pg_dump` / `pg_restore` 后完整保留；活跃的网络阻塞等待属于瞬态会话，重启后需由客户端重新建连发起。
