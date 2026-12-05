---
author: PGSTY
title: A production checklist for pg_tde
description: The small set of installation, key custody, WAL, backup, and recovery checks to complete before enabling
  TDE in production.
date: 2026-11-07
tags:
- operations
- security
- backup
translation_notice: false
upstream_link: https://github.com/percona/pg_tde
upstream_name: percona/pg_tde documentation
upstream_copyright: Copyright © 2024–2025 Percona LLC and/or its affiliates
upstream_license: LicenseRef-pg-tde
upstream_notice: /docs/tde/upstream/site/attribution/
upstream_ref: 5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a
upstream_modified: true
upstream_source: percona-20261121
type: docs
---

> This is the Percona pg_tde 2.3.0 manual. For the paired build, backup tools and major upgrades, see [PG TDE on Mimus](/docs/tde/).

An editorial reading note by PGSTY, based on the upstream documentation.


Before enabling encryption, make the key provider and recovery path as concrete as the database configuration.

## Checklist {#checklist}

- Confirm the Percona PostgreSQL and pg_tde versions are compatible.
- Load `pg_tde` through `shared_preload_libraries` and create the extension in every database that needs it.
- Use an external KMS or KMIP-compatible provider for production; keep keyring files for development and testing.
- Create and verify a principal key before creating encrypted tables.
- Test `tde_heap` on a new table and on a disposable copy of an existing table.
- If WAL encryption is enabled, use the pg_tde-aware archive and restore tools.
- Back up the provider configuration and document how the server obtains historical keys.
- Test restore, replica creation, major upgrade, and provider outage procedures.
- Record which objects are outside the encryption scope, including temporary files and statistics.

## Related documentation {#related-documentation}

- [Install pg_tde](/docs/tde/upstream/install/)
- [Configure key management](/docs/tde/upstream/global-key-provider-configuration/overview/)
- [Validate encryption](/docs/tde/upstream/test/)
- [Configure WAL encryption](/docs/tde/upstream/wal-encryption/)
- [Understand limitations](/docs/tde/upstream/index/tde-limitations/)

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/percona/blog/guide/production-checklist.md) · [Upstream source](https://github.com/percona/pg_tde)
