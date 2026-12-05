---
title: How pg_tde works
linkTitle: How it works
description: How pg_tde applies encryption within the PostgreSQL storage path.
type: docs
translation_notice: false
upstream_link: https://github.com/percona/pg_tde/blob/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a/documentation/docs/index/how-does-tde-work.md
upstream_name: percona/pg_tde documentation
upstream_copyright: Copyright © 2024–2025 Percona LLC and/or its affiliates
upstream_license: LicenseRef-pg-tde
upstream_notice: /docs/tde/upstream/site/attribution/
upstream_ref: 5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a
upstream_modified: true
weight: 140
upstream_source: percona-20261121
---

> This is the Percona pg_tde 2.3.0 manual. For the paired build, backup tools and major upgrades, see [PG TDE on Mimus](/docs/tde/).

To encrypt the data, two types of keys are used:

* **Internal encryption keys** to encrypt user data. They are stored internally, near the data that they encrypt.
* The **principal key** to encrypt database keys. It is kept separately from the database keys and is managed externally in the key management store.

> [!NOTE]
> For more information on managing and storing principal keys externally, including supported key management systems and the local keyring option, see [Key management overview](/docs/tde/upstream/global-key-provider-configuration/overview/).

The encryption process works as follows:

![image](/docs/tde/upstream/assets/images/tde-flow.png)

When a user creates an encrypted table using `pg_tde`, a new random key is generated internally for that table and is encrypted using the AES-CBC cipher algorithm. This key is used to encrypt all data the user inserts in that table. Eventually the encrypted data gets stored in the underlying storage.

The internal key itself is encrypted using the principal key. The principal key is stored externally in the key management store.

Similarly when the user queries the encrypted table, the principal key is retrieved from the key store to decrypt the internal key. Then the same unique internal key for that table is used to decrypt the data, and unencrypted data gets returned to the user. So, effectively, every TDE table has a unique key, and each table key is encrypted using the principal key.

[Understand the encrypted data scope ](/docs/tde/upstream/index/tde-encrypts/)

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/percona/index/how-does-tde-work.md) · [Upstream source](https://github.com/percona/pg_tde/blob/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a/documentation/docs/index/how-does-tde-work.md)
