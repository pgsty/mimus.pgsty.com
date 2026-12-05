---
title: Maintenance and coverage
description: Reading features, translation coverage, and validation scope.
weight: 30
upstream_source: pgedge
upstream_link: https://github.com/pgEdge/spock/tree/4ac1aec2f0807dc7ee806ab99a6e99a4556186df
type: docs
---

> The upstream Spock manual covers 6.0.0-beta.2 and includes 5.0 maintenance notes. For deployment, configuration and recovery on Mimus, use [Spock 5.0.15](/docs/spock/).

## Reading and feedback {#reading}

Search for function names, settings, or terms. Page controls provide light/dark modes, Paper / Slate / Ink / Terminal presets, Markdown, and print views. Paired translations support Duo View.

This site maintains documentation, not pgEdge software support. Report software issues to the relevant upstream repository. Documentation updates compare the pinned snapshot with a new revision before updating the import manifest.

## Coverage {#coverage}

The four pinned upstream manuals have 118 English/Chinese page pairs, including section indexes, function references, release notes and source notices. Technical examples were compared with the English Markdown. Deployment procedures have not been exercised against a database in this documentation review.

## Known upstream issues {#upstream-issues}

- Step 3 of the [two-node tutorial](/docs/spock/upstream/spock/two-node/) asks readers to edit `pg_hba.conf`, but its example path ends in `postgresql.conf`. Authentication rules belong in the instance's actual `pg_hba.conf`; `SHOW hba_file;` reports its location.
- The [limitations page](/docs/spock/upstream/spock/limitations/#ddl-statements-not-replicated) lists `CREATE TABLE...AS...` under statements that are not replicated, then says that it is replicated. This contradiction is preserved from the snapshot; verify behavior for the version in use.

These issues occur in the pinned source snapshot and have not been submitted upstream by this site. Editorial notes are identified separately from the source text.

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/about/maintenance.md) · [Upstream source](https://github.com/pgEdge/spock/tree/4ac1aec2f0807dc7ee806ab99a6e99a4556186df)
