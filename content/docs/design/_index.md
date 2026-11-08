---
title: Design
description: "Architecture decision records for Mimus: the context, options, evidence and cost of each decision, and what is still open."
weight: 100
icon: fa-solid fa-pen-ruler
no_list: true
menus:
  main:
    identifier: docs-design
    parent: docs
    weight: 100
    params:
      icon: fa-solid fa-pen-ruler
---

> [!NOTE]
> This section is written in Chinese and has not been translated yet. Read the [Chinese version](/zh/docs/design/).
> The decision log below links to each record; each record page carries the same outline as its Chinese peer.

## Decision log {#log}

| No. | Decision | Status |
| --- | --- | --- |
| D1 | [One base, capabilities on demand](/docs/design/one-base/) | Accepted |
| D2 | [Session protocols through a kernel hook, service protocols through gateways](/docs/design/protocol-access/) | Accepted |
| D3 | [MySQL compatibility: a protocol hook plus an extension](/docs/design/mysql-hook/) | Accepted |
| D4 | [Kernel patches add, never change; abidiff guards the ABI](/docs/design/add-only/) | Accepted (CI gate pending) |
| D5 | [Transparent encryption: carry the Percona patch](/docs/design/tde/) | Accepted (rewrite pending) |
| D6 | [Babelfish and IvorySQL stay outside the base](/docs/design/babelfish-ivorysql/) | Accepted for Mimus 1; Mimus 2 open |
| D7 | [OrioleDB: separate fork, or an add-only rewrite](/docs/design/orioledb/) | Open |
| D8 | [The unified base: it runs, but it is not the direction](/docs/design/unified-base/) | Rejected (kept as research) |
| D9 | [Extensions: three compatibility grades and a core set](/docs/design/extensions/) | Accepted |
| D10 | [Release order: OpenHalo 18, then Mimus 18, then PG 19](/docs/design/cadence/) | Accepted |
| D11 | [Open questions](/docs/design/open-questions/) | — |
{.wide}

## Status terms {#status}

## How the decisions were reached {#history}
