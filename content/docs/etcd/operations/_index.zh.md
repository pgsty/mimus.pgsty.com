---
title: "运维"
description: "监控、排障与构建 pgetcd。"
weight: 60
icon: fa-solid fa-gears
---

运行、排查与从源码构建 `pgetcd` 和 `pg_etcd` 的运维指南：

- [监控](/docs/etcd/operations/monitoring/)——诊断 HTTPS 端点（`/livez`、`/readyz`、`/health`、`/version`、`/metrics`）、Prometheus 指标、平滑停机与单主库切换要求。
- [排障](/docs/etcd/operations/troubleshooting/)——启动报错、双向 TLS、就绪状态、容量限制与未知 `COMMIT` 结果的处理流程，以及 `v0.1.0-rc2` 已知问题规避方案。
- [从源码构建](/docs/etcd/operations/build/)——仓库目录结构、锁定工具链与依赖、编译命令及验证测试套件。
