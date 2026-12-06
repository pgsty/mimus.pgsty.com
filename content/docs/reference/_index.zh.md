---
title: 参考手册
linkTitle: 参考手册
description: Mimus 协议与能力矩阵、预加载与 GUC 参数速查、19.0.1-r4 验收结果及九层内核补丁清单。
weight: 40
icon: fa-solid fa-table-list
cascade:
  theme_color: '#6e5225'
  theme_color_dark: '#dcb474'
---

本栏目汇总精确的技术规格表、端口与参数速查、产品验收数据以及内核补丁源码清单。

- [协议、端口与能力矩阵](/zh/docs/reference/matrix/) — 八种线缆协议与核心引擎能力的端口、实现形态、开源许可与当前成熟度总表。
- [预加载配置与服务端参数](/zh/docs/reference/configuration/) — 常用 `shared_preload_libraries` 组合，以及 `mimus`、`mysql`、`babelfish`、`pg_tde`、`spock` 核心 GUC 参数速查。
- [19.0.1-r4 验证与测试矩阵](/zh/docs/reference/verification/) — Debian 13 amd64 验收数据、12 种受测组合、上游回归基线与候选镜像摘要。
- [内核补丁清单（000–401）](/zh/docs/reference/patches/) — `patch/series.json` 的九层累积顺序、上游基线提交、冻结 Git 树与适配范围。
{.cards}
