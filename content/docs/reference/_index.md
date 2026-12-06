---
title: Reference
linkTitle: Reference
description: Authoritative lookup tables for Mimus wire protocols, server parameters, 19.0.1-r4 verification results, and the nine kernel patch layers.
weight: 40
icon: fa-solid fa-table-list
cascade:
  theme_color: '#6e5225'
  theme_color_dark: '#dcb474'
---

Consult these technical reference pages for exact protocol ports, preload profiles, GUC settings, product acceptance data, and patch-series source identities.

- [Protocol, port and capability matrix](/docs/reference/matrix/) — Side-by-side summary of all eight wire protocols, core engine capabilities, licenses, and integration maturity.
- [Preload profiles and server parameters](/docs/reference/configuration/) — Consolidated `shared_preload_libraries` combinations and key `mimus`, `mysql`, `babelfish`, `pg_tde`, and `spock` GUC settings.
- [19.0.1-r4 verification and test matrix](/docs/reference/verification/) — Debian 13 amd64 acceptance counts, 12 tested combinations, upstream regression baselines, and OCI digests.
- [Kernel patch manifest (000–401)](/docs/reference/patches/) — Exact build order, upstream baselines, Git trees, and adaptation scope for `patch/series.json`.
{.cards}
