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
pip install "onedoorai[presidio]"   # the open guardrail's Presidio layer (since 1.1.5)
pip install "onedoorai[classifier]" # the open guardrail's prompt-injection classifier (since 1.1.5)
pip install "onedoorai[oidc]"       # the OIDC identity adapter (since 1.1.6)
pip install "onedoorai[login]"      # onedoorai login with the operating system's keychain (since 1.1.6)
```

The `inspect` extra is tested with `inspect_ai` 0.3.292, 0.3.293 and 0.3.294, and allows 0.3.292 up to, not including,
0.3.300. The upper bound moves one Inspect release at a time, and only after the plug-in's tests pass on that release.
The runner and dashboard images install exactly 0.3.294, the newest tested release.

The `dashboard` extra requires `opentelemetry-api<1.46` (since 1.1.7): 1.46.0 breaks the telemetry of the FastAPI
release the dashboard uses, and every request answered 500. The dashboard image pins 1.45.3.

To install the command line with every dependency pinned by hash (the release's `requirements/cli.txt`):
`pip install --require-hashes -r requirements/cli.txt && pip install --no-deps onedoorai==1.1.7`.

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
| `onedoorai login` | (since 1.1.6) your own key from the key desk: a browser sign-in with PKCE (`--device` where the settings allow it), the key kept in your keychain (`onedoorai[login]`; [the key desk](../concepts/identity.md#people-and-the-key-desk)) |
| `onedoorai run -- <tool>` | (since 1.1.6) runs a tool with your key in its environment only (`LLM_KEY` and `OPENAI_API_KEY`) |
| `onedoorai agents stop`, `start` | (since 1.1.6) blocks or unblocks one agent's key at once, from the runner or by an operator ([stopping an agent](../concepts/identity.md#stopping-an-agent)) |
| `onedoorai doctor` | (since 1.1.6) checks what the door depends on: each vLLM endpoint answers and serves its model; changes nothing ([your own vLLM](../open-edition/own-models.md#checking-an-endpoint)) |
| `onedoorai jwks` | (since 1.1.6) publishes allow-listed issuers' signing keys for the Google gateway; run by its own job, or from GitHub Actions ([OIDC agents](../google-cloud/oidc.md)) |
| `onedoorai retest` | the retirement re-test of a model's replacement: `plan`, `propose`, `report` |
| `onedoorai keys`, `budgets`, `pricecheck`, `audit` | run by the runner: make, keep and delete team keys; budget lines; the price check; the admin record. Since 1.1.5 `keys --teams` also makes and updates the teams, budgets and limits from the settings, `keys --key-store files` writes to the files key store, and `audit --store` writes the admin record to an evidence store (the [open edition](../open-edition/running.md#the-jobs)) |

## Modules

| Module | What it is |
|---|---|
| `onedoorai.litellm.guard` | the request filter that sees the raw request before LiteLLM does |
| `onedoorai.adapters.guardrail.model_armor.FullArmor` | a Model Armor guardrail that reads every message and every answer, or refuses the call (also still at `onedoorai.litellm.armor`) |
| `onedoorai.litellm.usage` | one usage record per call, never the words |
| `onedoorai.inspect` | the Inspect plug-in (loaded by Inspect; `INSPECT_REQUIRED_HOOKS=onedoorai/onedoorai_correlation`) and catalogue prices for Inspect |
| `onedoorai.core.adapters` | the adapter interface: model provider, guardrail, identity, cost sink, evidence store and (since 1.1.5) key store, found by entry points (`onedoorai.<kind>`); fail closed enforced by the core |
| `onedoorai.adapters` | the built-in adapters: `vertex`, `model-armor`, `google`, `bigquery`, `gcs`; (since 1.1.4) `postgres` and `files`; (since 1.1.5) `gemini`, `ollama`, `rules`, `presidio`, `classifier`, `s3`, and the key stores `secret-manager` and `files`; (since 1.1.6) `vllm` and `oidc` |
| `onedoorai.litellm.guardrail.DoorGuardrail` | the open edition's guardrail bridge: runs the open layers, fails closed, holds streamed answers (since 1.1.5; [the open guardrail](../open-edition/guardrail.md)) |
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
| `ghcr.io/fluxorsoft/onedoorai/door` | the open edition's door: LiteLLM, the rule check and Presidio (since 1.1.5, [open edition](../open-edition/index.md)) |
| `ghcr.io/fluxorsoft/onedoorai/door-classifier` | the same with the prompt-injection classifier (Qwen3Guard-Gen-0.6B, CPU) |
| `ghcr.io/fluxorsoft/onedoorai/door-gpu` | the same for an NVIDIA GPU: built and published, not tested live on a GPU; T4 speed measured separately ([the GPU profile](../open-edition/gpu.md)) |
| `ghcr.io/fluxorsoft/onedoorai/runner-open` | the open edition's jobs and eval gate |

They are signed. The open edition's `open/compose.yaml` names OneDoorAI's images by version tag (`1.1.7`) and the
third-party images by digest. Verify with cosign 3 or newer:

```bash
cosign verify ghcr.io/fluxorsoft/onedoorai/gateway:1.1.7 \
  --certificate-identity-regexp '^https://github.com/fluxorsoft/onedoorai/' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Since 1.1.6 each image also carries a signed SPDX SBOM, attached as a cosign attestation (`--type spdxjson`); the
images that verify OIDC tokens (gateway, door, door-classifier, door-gpu) must list PyJWT and cryptography, or the
release stops ([how OneDoorAI is released](releasing.md)). The key desk runs from the `door` image on the open edition
(`GATEWAY_ROLE: keydesk`).

Since 1.1.5 the `gateway` image sets `CHECKPOINT_DISABLE=1`, so Prisma's command line does not call
checkpoint.prisma.io when the gateway starts; the door images have it too.

Cloud Run cannot pull from GHCR directly: copy the images by digest to your Artifact Registry, or let the deploy
workflow build its own.
