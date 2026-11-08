---
title: "会话生命周期"
description: "连接、认证、池化会话、阻塞命令与订阅在时间线上的变化。"
weight: 30
icon: fa-solid fa-arrows-rotate
---

键与集合数据跨重启持久保存在 PostgreSQL 表中，而阻塞等待、Pub/Sub 订阅、客户端缓存路由与池化连接则包含会话级状态，需要显式的生命周期管理与清理。

## 阻塞命令与发布订阅 {#sessions}

- **阻塞等待登记（`redis._blocked`、`redis._block_keys`、`redis._ready`）：**
  1. 当阻塞命令（`BLPOP`、`BLMOVE`、`BZPOPMIN`、`XREAD BLOCK`、`XREADGROUP BLOCK`、`WAIT`）无法立即返回时，`redis.blocking_begin` 在表中记录等待者、逻辑库号、令牌、命令参数及回复协议版本。
  2. 当生产者向被监视的键写入数据（或等待超时）时，单个 PostgreSQL 事务会同时完成元素弹出并将编码好的回复帧写入 `redis._ready`，随后发出 PostgreSQL `NOTIFY` 唤醒信号。
  3. 在 `MULTI`/`EXEC` 内部，等待者只能看到整个 `EXEC` 队列执行完毕后的最终状态；在同一个 `EXEC` 中先推入又删除的元素绝不会被阻塞读取者取走。
  4. 网关通过 `redis.blocking_poll` 读取已保存的回复（不会再次执行弹出操作），或在客户端断开时调用 `redis.blocking_cancel` 删除登记。
- **Pub/Sub 与客户端缓存路由（`redis._pubsub_*`、`redis._tracking_*`）：**
  1. `redis.pubsub_open` 与 `redis.pubsub_change` 在 PostgreSQL 表中登记订阅关系并维护租约截止时间。
  2. 发布者在自身事务内将消息页写入 `redis._pubsub_message`（客户端缓存失效写入 `redis._tracking_pending`），并发送 `NOTIFY`。
  3. 网关通过 `redis.pubsub_poll` 分批拉取已提交记录。若网关异常退出，租约到期会自动回收遗留会话；当未读消息超出容量配额时，网关会主动关闭落后的订阅连接。

## 键过期与后台维护 {#expiry}

- **惰性过期：** 前台命令访问已过期的键时，会在当前事务内删除该过期行（或在只读路径上将其视为不存在）。
- **主动后台过期：** 通过 `shared_preload_libraries` 预加载 `pg_redis` 后，后台协调器会自动发现安装了扩展的数据库，并周期性分批删除 `redis._keyspace` 中的已过期行、清理到期阻塞与 Pub/Sub 租约、裁剪客户端缓存索引并整理变更计数，随后由 PostgreSQL `VACUUM` 回收表空间。
- **维护暂停（`DEBUG PAUSE-CRON 0|1`）：** 管理员可在 `redis._debug_control` 中写入绑定当前 postmaster 代次的控制行，暂停当前数据库的周期后台维护。后台进程在每轮维护事务开始时检查该控制行，暂停期间跳过周期清理，而前台命令与惰性过期正常执行。PostgreSQL 重启后进入新的 postmaster 代次，后台维护自动恢复默认开启状态。

## 连接池复用与服务关闭 {#connections}

- 每条客户端连接在网关内由唯一的写出协程（writer）负责发送回复。
- PostgreSQL 后端连接必须在业务事务提交完成且 `redis._pool_reset()` 确认会话空闲、清理成功（`ReadyForQuery = I` 且返回二进制 `true` 凭据）后，才会归还到对应身份的连接池。
- 凡是提交结果未知、复位失败、上下文取消或仍处于未结束事务中的连接，都会被直接关闭并从连接池丢弃。
- 关闭或重启网关与 PostgreSQL 会断开当前所有客户端连接。重启恢复会完整保留 PostgreSQL 中已提交的键与过期截止时间，而客户端需重新连接并重建 `WATCH`、阻塞等待、Pub/Sub 订阅与客户端缓存状态。
