---
title: "Adapters and levels"
description: "Six kinds of adapter chosen by name, seventeen built in, and a level for each that says how it was last proven."
---

# Adapters and levels

## Adapters

The core of OneDoorAI names no cloud and no gateway. What a cloud provides comes through **adapters**, chosen by name.
There are six kinds:

| Kind | What it does | Built in |
|---|---|---|
| `model_provider` | where models run: deployment rows, place rules, prices from the catalogue | `vertex` (Gemini on Vertex AI); `gemini` (the Gemini API) and `ollama` (local models), since 1.1.5; `vllm` (your own vLLM), since 1.1.6; `bedrock` (Amazon Bedrock, the AWS edition, since 1.1.8) |
| `guardrail` | checks every message and every answer, or refuses the call | `model-armor` (Model Armor); `rules`, `presidio` and `classifier` (the open guardrail), since 1.1.5; `bedrock-guardrails` (Amazon Bedrock Guardrails, the AWS edition, since 1.1.8) |
| `identity` | verifies signed identities: agents, the runner, pages behind a proxy | `google` (Google ID tokens and IAP assertions); `oidc` (any OpenID Connect provider's signed tokens), since 1.1.6 |
| `cost_sink` | where usage records go, and how they are read back | `bigquery` (through Cloud Logging); `postgres` (PostgreSQL, any machine) |
| `evidence_store` | write-once storage for evaluation evidence | `gcs` (Cloud Storage with a retention policy); `files` (a folder, any machine); `s3` (S3-compatible storage with conditional writes), since 1.1.5, and Amazon S3 with Object Lock on the AWS edition |
| `key_store` (since 1.1.5) | where the key step writes each key's value, and the eval gate reads eval keys | `secret-manager` (Secret Manager, the default); `files` (a folder, the open edition); `aws-secrets-manager` (AWS Secrets Manager, the AWS edition, since 1.1.8) |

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
[OPERATIONS](https://github.com/fluxorsoft/onedoorai/blob/v1.1.8/docs/OPERATIONS.md#the-postgresql-cost-sink-and-the-files-evidence-store)
has the details.

## The open edition's adapters

Since 1.1.5, the [open edition](../open-edition/index.md) runs on any Linux machine with Docker, with these, chosen in its catalogue
(`adapters: {guardrail: rules, cost_sink: postgres, evidence_store: s3, key_store: files}`):

- **`gemini` and `ollama` model providers**: the Gemini API with a paid-tier key, and local models
  ([models](../open-edition/models.md)).
- **`rules`, `presidio` and `classifier` guardrails**: the open guardrail's three layers on one bridge
  ([the open guardrail](../open-edition/guardrail.md)).
- **`s3` evidence store**: write-once by `If-None-Match: *`, its own request signing, and a write-once check
  ([evidence](../open-edition/evidence.md)).
- **`files` key store**: one version per write, folders 0700 and files 0600 ([the key store](../open-edition/key-store.md)).

On Google Cloud nothing changes: a kind not named gets the built-in Google Cloud adapter, as before.

## Levels

Each adapter has a level that says how it was last proven:

| Level | Meaning |
|---|---|
| **Certified** | a live pass against the real service for this release, or for an earlier release with the adapter's code unchanged since |
| **Tested** | a live pass for an earlier release only |
| **Community** | documented and unit-tested against the provider's published behaviour, with conformance tests with pretend services; no live guarantee |

Levels are written only from a live run's results, never by hand
(`adapters/<kind>/<name>/level.yaml`). Since 1.1.8 a live pass carries forward to the next release when the adapter's
code is unchanged (`scripts/levels.py carry` records the code's fingerprint with it); once the code changes, the check
fails until the adapter passes live again. A release in which an adapter is called Certified without a live pass for
it is refused by the publish workflow, and CI fails when the table in the README differs from the files.

## The levels in 1.1.8

Every adapter is Certified for 1.1.8 except the Google Secret Manager key store. The five AWS ones passed the live suite
on AWS (Europe, Stockholm) on 16 December 2026; the others carry forward their last live pass (1.1.7 for the open
edition's, 1.1.6 for the Google Cloud ones), because their code has not changed since.

| Kind | Adapter | Level | Release |
|---|---|---|---|
| model_provider | `bedrock` | Certified | 1.1.8 |
| model_provider | `gemini` | Certified | 1.1.8 |
| model_provider | `ollama` | Certified | 1.1.8 |
| model_provider | `vertex` | Certified | 1.1.8 |
| model_provider | `vllm` | Certified | 1.1.8 |
| guardrail | `bedrock-guardrails` | Certified | 1.1.8 |
| guardrail | `classifier` | Certified | 1.1.8 |
| guardrail | `model-armor` | Certified | 1.1.8 |
| guardrail | `presidio` | Certified | 1.1.8 |
| guardrail | `rules` | Certified | 1.1.8 |
| identity | `google` | Certified | 1.1.8 |
| identity | `oidc` | Certified | 1.1.8 |
| cost_sink | `bigquery` | Certified | 1.1.8 |
| cost_sink | `postgres` | Certified | 1.1.8 |
| evidence_store | `files` | Certified | 1.1.8 |
| evidence_store | `gcs` | Certified | 1.1.8 |
| evidence_store | `s3` | Certified | 1.1.8 |
| key_store | `aws-secrets-manager` | Certified | 1.1.8 |
| key_store | `files` | Certified | 1.1.8 |
| key_store | `secret-manager` | Community | none |

The `oidc` adapter covers any OpenID Connect provider, but only Keycloak is proven live: Entra ID, Okta and Auth0 are
Community ([identity](identity.md#provider-notes)).

## The levels in 1.1.7

Eleven adapters passed a live test for 1.1.7, all on the open edition, on 4 December 2026: postgres, the files evidence
store, the files key store, ollama, gemini, rules, presidio, the classifier, s3 (on SeaweedFS and on Cloudflare R2), vllm
(against vllm-0.34.0-cpu) and oidc (against keycloak-26.4.7). The Google Cloud adapters were not live-tested for 1.1.7
and stay Tested, from their pass for 1.1.6. The key store `secret-manager` stays Community.

| Kind | Adapter | Level | Last live pass |
|---|---|---|---|
| model_provider | `gemini` | Certified | 1.1.7 (2026-12-04) |
| model_provider | `ollama` | Certified | 1.1.7 (2026-12-04) |
| model_provider | `vertex` | Tested | 1.1.6 (2026-12-03) |
| model_provider | `vllm` | Certified | 1.1.7 (2026-12-04, against vllm-0.34.0-cpu) |
| guardrail | `classifier` | Certified | 1.1.7 (2026-12-04) |
| guardrail | `model-armor` | Tested | 1.1.6 (2026-12-03) |
| guardrail | `presidio` | Certified | 1.1.7 (2026-12-04) |
| guardrail | `rules` | Certified | 1.1.7 (2026-12-04) |
| identity | `google` | Tested | 1.1.6 (2026-12-03) |
| identity | `oidc` | Certified | 1.1.7 (2026-12-04, against keycloak-26.4.7) |
| cost_sink | `bigquery` | Tested | 1.1.6 (2026-12-03) |
| cost_sink | `postgres` | Certified | 1.1.7 (2026-12-04) |
| evidence_store | `files` | Certified | 1.1.7 (2026-12-04) |
| evidence_store | `gcs` | Tested | 1.1.6 (2026-12-03) |
| evidence_store | `s3` | Certified | 1.1.7 (2026-12-04) |
| key_store | `files` | Certified | 1.1.7 (2026-12-04) |
| key_store | `secret-manager` | Community | none |

The `oidc` adapter covers any OpenID Connect provider, but only Keycloak is proven live: Entra ID, Okta and Auth0 are
Community ([identity](identity.md#provider-notes)). Since 1.1.7, `scripts/levels.py check` without `--release` checks
the levels for the package's own version, as the publish step does, so the two cannot disagree.

## The levels in 1.1.6

Fifteen adapters passed a live test for 1.1.6. `gemini` is Tested: Google answered 503 all morning of
the live test, and its code is unchanged since 1.1.5, which it passed. The key store `secret-manager` stays Community.
A pass says what it was tested against (for example `against keycloak-26.4.7`), and only that is claimed.

| Kind | Adapter | Level | Last live pass |
|---|---|---|---|
| model_provider | `gemini` | Tested | 1.1.5 (2026-12-02) |
| model_provider | `ollama` | Certified | 1.1.6 (2026-12-03) |
| model_provider | `vertex` | Certified | 1.1.6 (2026-12-03) |
| model_provider | `vllm` | Certified | 1.1.6 (2026-12-03, against vllm-0.34.0-cpu) |
| guardrail | `classifier` | Certified | 1.1.6 (2026-12-03) |
| guardrail | `model-armor` | Certified | 1.1.6 (2026-12-03) |
| guardrail | `presidio` | Certified | 1.1.6 (2026-12-03) |
| guardrail | `rules` | Certified | 1.1.6 (2026-12-03) |
| identity | `google` | Certified | 1.1.6 (2026-12-03) |
| identity | `oidc` | Certified | 1.1.6 (2026-12-03, against keycloak-26.4.7) |
| cost_sink | `bigquery` | Certified | 1.1.6 (2026-12-03) |
| cost_sink | `postgres` | Certified | 1.1.6 (2026-12-03) |
| evidence_store | `files` | Certified | 1.1.6 (2026-12-03) |
| evidence_store | `gcs` | Certified | 1.1.6 (2026-12-03) |
| evidence_store | `s3` | Certified | 1.1.6 (2026-12-03) |
| key_store | `files` | Certified | 1.1.6 (2026-12-03) |
| key_store | `secret-manager` | Community | none |

The `oidc` adapter covers any OpenID Connect provider, but only Keycloak is proven live: Entra ID, Okta and Auth0 are
Community, documented and unit-tested against each provider's published behaviour
([identity](identity.md#provider-notes)). Since 1.1.6 one live suite, `live/run.py --edition google|open`, writes the
results the levels are recorded from ([how OneDoorAI is released](../reference/releasing.md)).

## The levels in 1.1.5

Fourteen adapters passed a live test for 1.1.5. The key store `secret-manager` stays Community: it is the key step's
existing code behind the new interface.

| Kind | Adapter | Level | Last live pass |
|---|---|---|---|
| model_provider | `gemini` | Certified | 1.1.5 (2026-12-02) |
| model_provider | `ollama` | Certified | 1.1.5 (2026-12-02) |
| model_provider | `vertex` | Certified | 1.1.5 (2026-12-02) |
| guardrail | `classifier` | Certified | 1.1.5 (2026-12-02) |
| guardrail | `model-armor` | Certified | 1.1.5 (2026-12-02) |
| guardrail | `presidio` | Certified | 1.1.5 (2026-12-02) |
| guardrail | `rules` | Certified | 1.1.5 (2026-12-02) |
| identity | `google` | Certified | 1.1.5 (2026-12-02) |
| cost_sink | `bigquery` | Certified | 1.1.5 (2026-12-02) |
| cost_sink | `postgres` | Certified | 1.1.5 (2026-12-02) |
| evidence_store | `files` | Certified | 1.1.5 (2026-12-02) |
| evidence_store | `gcs` | Certified | 1.1.5 (2026-12-02) |
| evidence_store | `s3` | Certified | 1.1.5 (2026-12-02) |
| key_store | `files` | Certified | 1.1.5 (2026-12-02) |
| key_store | `secret-manager` | Community | none |

Every adapter is covered by conformance tests with pretend services on every change
([tests/test_adapters.py](https://github.com/fluxorsoft/onedoorai/blob/v1.1.8/tests/test_adapters.py)).
