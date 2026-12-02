---
title: "Adapters and levels"
description: "Five kinds of adapter chosen by name, seven built in, and a level for each that says how it was last proven."
---

# Adapters and levels

## Adapters

The core of OneDoorAI names no cloud and no gateway. What a cloud provides comes through **adapters**, chosen by name.
There are five kinds:

| Kind | What it does | Built in |
|---|---|---|
| `model_provider` | where models run: deployment rows, place rules, prices from the catalogue | `vertex` (Gemini on Vertex AI) |
| `guardrail` | checks every message and every answer, or refuses the call | `model-armor` (Model Armor) |
| `identity` | verifies signed identities: agents, the runner, pages behind a proxy | `google` (Google ID tokens and IAP assertions) |
| `cost_sink` | where usage records go, and how they are read back | `bigquery` (through Cloud Logging); `postgres` (PostgreSQL, any machine) |
| `evidence_store` | write-once storage for evaluation evidence | `gcs` (Cloud Storage with a retention policy); `files` (a folder, any machine) |

Each kind is found through a Python entry point group, `onedoorai.<kind>`, so another package can add an adapter
without a change to OneDoorAI. The interface is `onedoorai.core.adapters`.

The core enforces two rules for every adapter: **every guardrail fails closed** (a raise, a timeout or an incomplete
check refuses the call), and **a cost sink never fails a call**.

A schema 3 catalogue may name the adapter of each kind:

```yaml
schema: 3
adapters:
  evidence_store: gcs
```

A kind not named gets the built-in Google Cloud adapter, as before. The plan refuses a name this release does not
install.

## PostgreSQL and files, for any machine

Since 1.1.4, two adapters run without a cloud, both off by default:

- **`postgres` cost sink.** `COST_SINK=postgres` with `COST_SINK_DSN` (or `COST_SINK_DSN_FILE`, a mounted secret) makes
  the gateway also write each usage record to a PostgreSQL table, on a background thread: a slow or absent database
  never holds up or fails a call. The table, its indexes and two roles come from `postgres.sql`: the gateway's role may
  only insert, the dashboard's only select. If 10,000 records are already waiting, a new one is dropped from PostgreSQL
  only (its log line is kept), and the gateway logs `llm cost sink dropped records` with a count.
- **`files` evidence store.** `onedoorai gate --store files --bucket /srv/evidence` (or `EVIDENCE_STORE=files` with
  `EVIDENCE_DIR`). A file is never replaced, and stored files are made read-only. Write-once is the adapter's promise,
  not the disk's: give the gate create rights and the dashboard read rights only, and back the folder up.

The bigquery and postgres cost sinks can also add up records themselves (`aggregate`), so the
[dashboard](../dashboard/index.md) reads small sums rather than a million rows.
[OPERATIONS](https://github.com/fluxorsoft/onedoorai/blob/v1.1.4/docs/OPERATIONS.md#the-postgresql-cost-sink-and-the-files-evidence-store)
has the details.

## Levels

Each adapter has a level that says how it was last proven:

| Level | Meaning |
|---|---|
| **Certified** | a live pass against the real service for this release |
| **Tested** | a live pass for an earlier release only |
| **Community** | conformance tests with pretend services only |

Levels are written only from a live run's results, never by hand
(`adapters/<kind>/<name>/level.yaml`). A release in which an adapter is called Certified without its own live pass is
refused by the publish workflow, and CI fails when the table in the README differs from the files.

## The levels in 1.1.4

All seven adapters passed a live test for 1.1.4:

| Kind | Adapter | Level | Last live pass |
|---|---|---|---|
| model_provider | `vertex` | Certified | 1.1.4 (2026-12-01) |
| guardrail | `model-armor` | Certified | 1.1.4 (2026-12-02) |
| identity | `google` | Certified | 1.1.4 (2026-12-02) |
| cost_sink | `bigquery` | Certified | 1.1.4 (2026-12-02) |
| cost_sink | `postgres` | Certified | 1.1.4 (2026-12-01) |
| evidence_store | `files` | Certified | 1.1.4 (2026-12-01) |
| evidence_store | `gcs` | Certified | 1.1.4 (2026-12-02) |

Every adapter is covered by conformance tests with pretend services on every change
([tests/test_adapters.py](https://github.com/fluxorsoft/onedoorai/blob/v1.1.4/tests/test_adapters.py)).
