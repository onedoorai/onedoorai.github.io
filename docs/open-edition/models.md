---
title: "Models on the open edition"
description: "Gemini through the Gemini API with a paid-tier key, local models through Ollama, and your own vLLM."
---

# Models

Three model providers serve the open edition ([adapters and levels](../concepts/adapters.md#the-levels-in-118)):
`ollama`, `vllm` and `gemini` are Certified for 1.1.8: their live run for 1.1.7 (4 December 2026) carries forward,
because their code has not changed since.

| Provider | Catalogue | Row in the door's config | Notes |
|---|---|---|---|
| `gemini` | `provider: gemini`, `locations: [global]`, a `price` | `gemini/<model>`, key `os.environ/GEMINI_API_KEY` | the door reads the key from the key store at start |
| `ollama` | `provider: ollama`, `locations: [local]`, a `price` if you want local calls counted | `ollama_chat/<model>` at `OLLAMA_API_BASE` | no data leaves your machines; the model's licence is yours to accept; name it without `:` |
| `vllm` (since 1.1.6) | `provider: vllm`, `endpoint`, `licence`, a `price` (configured or derived) | `hosted_vllm/<served name>` at `<endpoint>/v1` | your own vLLM: [your own vLLM](own-models.md) |

`clouds/vm` writes the rows from the catalogue ([settings](settings.md)); you never write the door's config by hand.

## Gemini through the Gemini API

!!! warning "Use a paid-tier key"
    On the Gemini API's free tier, Google may use what is sent to improve its products. Never send real data with a
    free key.

The Gemini API key is the platform's, not a team's. It goes into the key store once
([the platform's own keys](key-store.md#the-platforms-own-keys)), and the door reads its newest version at start.

Give each Gemini model a `price` in the catalogue (US dollars per million input and output tokens, copied from the
provider's list price): every usage record's `cost_usd` is worked out from it. In the live test of 1.1.5, the cost in
every record equalled the catalogue price for its tokens.

## Local models through Ollama

The `ollama` profile runs Ollama inside the Compose network, with no published port. The example uses `qwen3-0.6b`
(Qwen3 0.6B, Apache-2.0), a small model that runs on a CPU:

```bash
docker compose exec ollama ollama pull qwen3:0.6b && docker compose exec ollama ollama cp qwen3:0.6b qwen3-0.6b
```

The copy gives the model a name without `:`, which the catalogue needs. The cost is the machine's; give the model a `price`
only if you want its calls counted.

## Your own vLLM

Since 1.1.6 a model you serve yourself on vLLM can sit behind the door beside the others, checked by the same guardrail
and counted in the same budgets and usage records. On the open edition it may be any endpoint you control; an example
Compose file runs vLLM beside the door, on a CPU or an NVIDIA GPU. [Your own vLLM](own-models.md) has the catalogue,
the key, the cost and the example.

## Failover

Failover works as on any edition: a team model's `fallback` is another of its models. In the example, the support
team's `chat` (Gemini) falls back to its local model, so a failing Gemini call is answered by Ollama on the machine. The live
test of 1.1.5 ran a fallback from a failing model to the local one.

A key keeps the list of models its team had when the key was made. When you give a team a new model, or a fallback,
set `keys_follow_team: true` in the catalogue (off by default) so the key step adds it to the team's existing keys, or
rotate the keys. Otherwise the old keys get 403 on the new model, and a fallback to it fails
([keys that follow the team file](../concepts/teams-and-keys.md#keys-that-follow-the-team-file)).

## What was tested

In the live test of 1.1.5: Ollama (`qwen3:0.6b`, cost 0); a fallback from a failing model to the local one; Gemini
through the Gemini API (synthetic data), its cost in every record equal to the catalogue price for its tokens; and an
eval gate run with a Gemini candidate and judge.

In the live test of 1.1.6 (3 December 2026): vLLM 0.34.0 on a CPU (`Qwen/Qwen3-0.6B`) answered, whole and streamed; a
card number refused; the reasoning checked; `cost_source: derived` with the exact cost; a fallback to Ollama with vLLM
stopped; and the gate with a vLLM candidate, its licence in the evidence. The Gemini API was not tested live in 1.1.6
(Google answered 503 all morning).

In the live test of 1.1.7 (4 December 2026, one VM): Ollama, Gemini through the Gemini API and vLLM (vllm-openai-cpu
0.34.0) all passed, so the three are Certified for 1.1.7.
