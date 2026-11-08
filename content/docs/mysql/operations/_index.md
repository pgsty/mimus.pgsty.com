---
title: "Operations"
description: "Build, package, test and keep OpenHalo 18 in step with openHalo upstream."
weight: 50
icon: fa-solid fa-gears
---

This section covers building and packaging OpenHalo 18, running the PostgreSQL and MySQL verification suites, and regenerating the grammar and SQL layers when openHalo upstream advances.

- [Build and install](/docs/mysql/operations/install/)
  Build dependencies, `configure` flags, VPATH and PGXS builds, RPM packaging layout, remote access and upgrade boundaries.
- [Testing](/docs/mysql/operations/testing/)
  Running PostgreSQL regression and isolation suites with `aux_mysql` preloaded, the bundled MySQL test scripts, external drivers, `sysbench` and extension smoke checks.
- [Tracking upstream](/docs/mysql/operations/upstream/)
  Regenerating `mys_gram.y` and `aux_mysql.sql` from the `pg14` branch with `port_grammar.py` and `port_aux_sql.py`, plus how the 36 upstream commits up to `90fc8d7` were handled.
{.cards}
