---
upstream_link: https://github.com/percona/pg_tde/tree/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a
title: Percona pg_tde 2.3.0 upstream manuals
linkTitle: Percona pg_tde 2.3.0
description: The complete pg_tde documentation, organized from first principles through installation, operations,
  and reference.
type: docs
sidebar_root_for: self
sidebar_root_link_self: true
cascade:
  type: docs
  theme_color: '#115e4b'
  theme_color_dark: '#5cd6b8'
  upstream_name: percona/pg_tde documentation
  upstream_copyright: Copyright © 2024–2025 Percona LLC and/or its affiliates
  upstream_license: LicenseRef-pg-tde
  upstream_notice: /docs/tde/upstream/site/attribution/
  upstream_ref: 5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a
  upstream_modified: true
  upstream_source: percona-20261121
upstream_source: percona-20261121
weight: 40
icon: fa-solid fa-shield-halved
---

> [!NOTE] Upstream Percona pg_tde 2.3.0 reference
> For the paired Mimus build, backup verification tools and major upgrades, see [PG TDE on Mimus](/docs/tde/).

The pg_tde documentation follows the path a production PostgreSQL deployment takes: understand the encryption model, install the extension, configure key custody, validate encrypted tables, then operate WAL, backups, recovery, and upgrades.

The current release is [pg_tde 2.3.0](/docs/tde/upstream/release-notes/release-notes-v2.3.0/), adding PostgreSQL 19 support and pg_tde-aware WAL record inspection. The Chinese edition includes these reviewed incremental changes.

- [Overview](/docs/tde/upstream/index/) — understand TDE, pg_tde, supported deployments, and limitations.
- [Get started](/docs/tde/upstream/install/) — install the package and create the extension.
- [Key management](/docs/tde/upstream/global-key-provider-configuration/) — configure KMS providers and principal keys.
- [Technical reference](/docs/tde/upstream/advanced-topics/) — architecture, functions, GUC variables, and replication.
- [Operations](/docs/tde/upstream/how-to/) — backup, restore, enforcement, multi-tenancy, and upgrades.
- [Release notes](/docs/tde/upstream/release-notes/) — follow compatibility and change history.

{.cards}

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/percona/_index.md) · [Upstream source](https://github.com/percona/pg_tde/tree/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a)
