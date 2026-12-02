---
title: "Models on the open edition"
description: "Gemini through the Gemini API with a paid-tier key, and local models through Ollama."
---

# Models

Two model providers serve the open edition, both Certified for 1.1.5 by a live run
([adapters and levels](../concepts/adapters.md#the-levels-in-115)):

| Provider | Catalogue | Row in the door's config | Notes |
|---|---|---|---|
| `gemini` | `provider: gemini`, `locations: [global]`, a `price` | `gemini/<model>`, key `os.environ/GEMINI_API_KEY` | the door reads the key from the key store at start |
| `ollama` | `provider: ollama`, `locations: [local]`, a `price` if you want local calls counted | `ollama_chat/<model>` at `OLLAMA_API_BASE` | no data leaves your machines; the model's licence is yours to accept; name it without `:` |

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

## Failover

Failover works as on any edition: a team model's `fallback` is another of its models. In the example, the support
team's `chat` (Gemini) falls back to its local model, so a failing Gemini call is answered by Ollama on the machine. The live
test of 1.1.5 ran a fallback from a failing model to the local one.

## What was tested

In the live test of 1.1.5: Ollama (`qwen3:0.6b`, cost 0); a fallback from a failing model to the local one; Gemini
through the Gemini API (synthetic data), its cost in every record equal to the catalogue price for its tokens; and an
eval gate run with a Gemini candidate and judge.
