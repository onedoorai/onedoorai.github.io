---
title: "Releases"
description: "What OneDoorAI 1.1.1, 1.1.2 and 1.1.3 changed."
---

# Releases

Each release is a tag of [fluxorsoft/onedoorai](https://github.com/fluxorsoft/onedoorai/releases), the
[onedoorai](https://pypi.org/project/onedoorai/) package at the same version, and signed images at
`ghcr.io/fluxorsoft/onedoorai/{gateway,runner,app}`. Additions are off by default: a deployment upgraded with the same
settings behaves as before, except for the fixes.

## 1.1.3

1 December 2026. [Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.3).
`pip install onedoorai==1.1.3`

**Fixes**

- **A streamed answer refused by the guardrail left no usage record.** The model had answered (and its tokens were
  spent) when Model Armor refused the held answer, but LiteLLM ran none of its logging hooks for it. Such a call now has
  one record (`ok: false`, `error_code` 400, the filters that matched, the tokens when the answer gave them); the caller
  sees the same refusal as before.
- **A streamed failure's record now matches a whole one's**: the provider model, `0` rather than null for tokens, cost
  and seconds, and LiteLLM's name for the error (`RateLimitError`, not `VertexAIError`).

**Additions**

- **The usage record names a refusal's filters** in a new field, `filters` (for example `["sdp"]`); null for every other
  call ([the usage record](reference/contract.md#6-the-usage-record)).
- **Settings schema 3: governed evaluation, as rules in files** (all optional; schema 2 settings plan unchanged): the
  catalogue's `evals:` block, a model's `status`, `suites` and `replaced_by`, a team model's own `suite`, and the eval
  team's `eval_keys:` ([settings versions](reference/contract.md#8-settings-versions)).
- **The Inspect plug-in, `pip install "onedoorai[inspect]"`**: every model call of an Inspect sample (the judge's too)
  carries the sample's own id as `X-Task-Id`, so each sample's usage records and cost join its `.eval` log; and
  `onedoorai.inspect.facts` gives Inspect the catalogue's prices
  ([evaluating](evaluation/index.md#one-id-per-sample-the-onedooraiinspect-plug-in)).
- **Adapters, chosen by name**: five kinds (model provider, guardrail, identity, cost sink, evidence store), each found
  through a Python entry point group. The Google Cloud edition's parts are the built-in adapters `vertex`,
  `model-armor`, `google`, `bigquery` and `gcs` (a new write-once evidence store). The core fails closed for every
  guardrail and never lets a cost sink fail a call. Model Armor's code moved to
  `onedoorai.adapters.guardrail.model_armor`; the old names still load it ([adapters](concepts/adapters.md)).
- **The eval gate, `onedoorai gate`**: runs a model's suites through the door with the eval team's keys, checks the
  thresholds, stores the evidence write-once, and writes a summary for every outcome. A model is approved in two
  reviewed steps: candidate, then `status: approved` ([the eval gate](evaluation/gate.md)).
- **Approval is for one evaluation configuration**: when the suites, the judge, the provider model or the guardrail
  change, approved models become stale, keep serving until a deadline in the settings, and are tested again
  ([states and deadlines](evaluation/states.md)).
- **The gate in the runner job**, off by default (`eval_gate`): inside the network, with the eval keys only the runner
  reads, and a write-once evidence bucket whose lock is its own step, run by a person
  ([running it](google-cloud/operations.md#the-eval-gate-eval_gate)).
- **The guardrail scorecard, `onedoorai/scorecard`**: attacks and normal questions; attacks stopped, false refusals,
  and the filters that refused ([the scorecard](evaluation/scorecard.md)).
- **The retirement re-test** (off unless a model says `replaced_by`): the replacement tested on the retiring model's
  suites and each affected team's own suite, with the cost per 1,000 samples, old and new ([the re-test](evaluation/retest.md)).
- **Governed evaluation in the onboarding template**, inert until turned on: `evals.yml`, `scorecard.yml` and an
  example eval team ([end to end](evaluation/end-to-end.md)).
- **Adapter levels**: written only from a live run's results; a release that calls an adapter Certified without its
  own live pass is refused ([levels](concepts/adapters.md#levels)).

## 1.1.2

30 November 2026. [Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.2).
`pip install onedoorai==1.1.2`

- **Fixed: a streamed call the provider refused left no usage record.** When a model's provider answered a streamed
  call with an error (a 429 when it is over its limit, a 503), LiteLLM reported it only to its proxy failure hook, which
  the usage record did not use. Every failed call now has one record (`ok: false`, with `error_code`), whole or
  streamed; the caller's error answer is not delayed.
- **A refusal names the guardrail and the filters that matched**: `Content blocked by Model Armor (modelarmor: sdp,
  pi_and_jailbreak)`, never the words that matched. The word `blocked` stays, as before
  ([the safety rule](reference/contract.md#3-the-safety-rule)).
- **The usage record's `cloud`** comes from the deployment's `GATEWAY_CLOUD`: `gcp` when it is not set (as before),
  `local` in the local Compose, which now also writes the usage record.
- **Model facts for evaluators** (`MODEL_INFO_ON=1`, off by default, the apps' door only): `GET /v1/model/info` answers
  with the calling key's models and a short list of facts; nothing else LiteLLM knows leaves. Evaluation tools such as
  Inspect then record cost.
- **The task id in LiteLLM's spend logs** (`TASK_IN_SPEND_LOGS=1`, off by default): the door sets LiteLLM's spend-logs
  metadata from `X-Task-Id` itself; callers still cannot send LiteLLM's headers, and the body is not changed.
- **New page: [evaluating through the door with Inspect](evaluation/index.md)**: the commands that work, a judge with
  its own key, task ids, refusals, free-tier limits, and Model Armor notes.

LiteLLM is still 1.110.3.

## 1.1.1: moved to fluxorsoft/onedoorai

29 November 2026. [Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.1).
`pip install onedoorai==1.1.1`

No functional change: the same code as 1.1.0, with new names and addresses only.

- The repository is now [github.com/fluxorsoft/onedoorai](https://github.com/fluxorsoft/onedoorai).
- The images are now at `ghcr.io/fluxorsoft/onedoorai/{gateway,runner,app}`. The 1.0.0 and 1.1.0 images stay at
  `ghcr.io/fluxorsoft/llm-gateway/...`.
- The `onedoorai` package on PyPI is published from it.
- Existing deployments from llm-gateway keep working as they are: no cloud resource, secret, service account or default
  changed. An onboarding repository moves by pointing its `uses:` line (and the `repository:` lines of its other
  workflows) at `fluxorsoft/onedoorai` and its pin at `v1.1.1`; its own identity pool is not affected, since it trusts
  the onboarding repository, not this one.

## Before 1.1.1

OneDoorAI was llm-gateway up to 1.1.0. That repository,
[fluxorsoft/llm-gateway](https://github.com/fluxorsoft/llm-gateway), stays as it is for readers of the book *One Door to
AI* and for existing deployments. 1.1.0 added the onboarding repository, the upgrade lane, keys made by LiteLLM, budget
alerts and cost reports, the developers' door, governance switches, and agents and tool servers; the
[Google Cloud edition](google-cloud/index.md) pages describe each.
