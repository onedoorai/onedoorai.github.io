---
title: "Python package and images"
description: "The onedoorai package on PyPI, its commands and modules, and the signed container images."
---

# Python package and images

## The package

The Python parts of OneDoorAI are on PyPI as [onedoorai](https://pypi.org/project/onedoorai/), Apache-2.0, for Python
3.11 or newer.

```bash
pip install onedoorai               # the command line
pip install "onedoorai[litellm]"    # also the parts that run inside a LiteLLM proxy
pip install "onedoorai[inspect]"    # the Inspect plug-in, the eval gate and the scorecard
pip install "onedoorai[dashboard]"  # the read-only dashboard (since 1.1.4)
pip install "onedoorai[postgres]"   # the PostgreSQL cost sink (since 1.1.4)
pip install "onedoorai[gcp]"        # the Google identity adapter's libraries (since 1.1.4)
```

The `inspect` extra is tested with `inspect_ai` 0.3.292, and allows 0.3.292 up to, not including, 0.3.300. The upper
bound moves one Inspect release at a time, and only after the plug-in's tests pass on that release. The runner and
dashboard images install exactly 0.3.292.

## Commands

| Command | What it does |
|---|---|
| `onedoorai admin --url https://...` | a local door to the gateway's admin service: adds your Google identity; then open `http://127.0.0.1:9000/ui/` |
| `onedoorai key` | prints your own key for the developers' door, using your Google sign-in |
| `onedoorai spend` | your own spend and daily limit on the developers' door |
| `onedoorai rotate` | proposes the next key-rotation step as edits to the team files |
| `onedoorai models` | catalogue models near their review date, and who uses them |
| `onedoorai gate` | the eval gate: a model's suites through the door, thresholds, write-once evidence, a summary for every outcome, the bot PR (`onedoorai[inspect]`) |
| `onedoorai dashboard` | the read-only dashboard; `--check` reads the settings and stops; `history` writes the settings' Git history as a file (`onedoorai[dashboard]`, since 1.1.4; [the dashboard](../dashboard/index.md)) |
| `onedoorai retest` | the retirement re-test of a model's replacement: `plan`, `propose`, `report` |
| `onedoorai keys`, `budgets`, `pricecheck`, `audit` | run by the runner: make, keep and delete team keys; budget lines; the price check; the admin record |

## Modules

| Module | What it is |
|---|---|
| `onedoorai.litellm.guard` | the request filter that sees the raw request before LiteLLM does |
| `onedoorai.adapters.guardrail.model_armor.FullArmor` | a Model Armor guardrail that reads every message and every answer, or refuses the call (also still at `onedoorai.litellm.armor`) |
| `onedoorai.litellm.usage` | one usage record per call, never the words |
| `onedoorai.inspect` | the Inspect plug-in (loaded by Inspect; `INSPECT_REQUIRED_HOOKS=onedoorai/onedoorai_correlation`) and catalogue prices for Inspect |
| `onedoorai.core.adapters` | the adapter interface: model provider, guardrail, identity, cost sink and evidence store, found by entry points (`onedoorai.<kind>`); fail closed enforced by the core |
| `onedoorai.adapters` | the built-in adapters: `vertex`, `model-armor`, `google`, `bigquery`, `gcs`, and (since 1.1.4) `postgres` and `files` |
| `onedoorai.dashboard` | the read-only dashboard (since 1.1.4) |
| `onedoorai/scorecard` | the guardrail scorecard, an Inspect task (`inspect eval onedoorai/scorecard`) |
| `onedoorai.evidence` | the evidence summary, the evaluation configuration's digest, and the states the settings rules check |

## Container images

| Image | For |
|---|---|
| `ghcr.io/fluxorsoft/onedoorai/gateway` | the gateway and the admin service |
| `ghcr.io/fluxorsoft/onedoorai/runner` | applies the settings; add yours: `FROM` it, `COPY settings /repo/settings/current` |
| `ghcr.io/fluxorsoft/onedoorai/app` | the example apps and the checks |
| `ghcr.io/fluxorsoft/onedoorai/dashboard` | the read-only dashboard (since 1.1.4); mount your settings at `/srv/settings` ([the dashboard](../dashboard/running.md)) |

They are signed. Verify with cosign 3 or newer:

```bash
cosign verify ghcr.io/fluxorsoft/onedoorai/gateway:1.1.4 \
  --certificate-identity-regexp '^https://github.com/fluxorsoft/onedoorai/' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Cloud Run cannot pull from GHCR directly: copy the images by digest to your Artifact Registry, or let the deploy
workflow build its own.
