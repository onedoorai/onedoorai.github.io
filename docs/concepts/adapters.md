---
title: "Adapters and levels"
description: "Five kinds of adapter chosen by name, and a level for each that says how it was last proven."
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
| `cost_sink` | where usage records go, and how they are read back | `bigquery` (through Cloud Logging) |
| `evidence_store` | write-once storage for evaluation evidence | `gcs` (Cloud Storage with a retention policy) |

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

## The levels in 1.1.3

| Kind | Adapter | Level | Last live pass |
|---|---|---|---|
| model_provider | `vertex` | Certified | 1.1.3 (2026-12-01) |
| guardrail | `model-armor` | Certified | 1.1.3 (2026-12-01) |
| identity | `google` | Certified | 1.1.3 (2026-12-01) |
| cost_sink | `bigquery` | Certified | 1.1.3 (2026-12-01) |
| evidence_store | `gcs` | Certified | 1.1.3 (2026-12-01) |

Every adapter is covered by conformance tests with pretend services on every change
([tests/test_adapters.py](https://github.com/fluxorsoft/onedoorai/blob/v1.1.3/tests/test_adapters.py)).
