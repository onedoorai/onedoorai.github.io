---
title: "Quickstart"
description: "Install the onedoorai package, and try the door on your own machine with pretend models."
---

# Quickstart

Two ways in: the Python package, and the door itself on your own machine. Neither needs a cloud account.

## Install the package

The Python parts of OneDoorAI are on PyPI as [onedoorai](https://pypi.org/project/onedoorai/). It needs Python 3.11 or
newer.

```bash
pip install onedoorai               # the command line
pip install "onedoorai[litellm]"    # also the parts that run inside a LiteLLM proxy
pip install "onedoorai[inspect]"    # the Inspect plug-in and the eval gate
```

The command line gives you `onedoorai admin`, `key`, `spend`, `rotate`, `models`, `gate` and `retest`.
[Python package and images](reference/package.md) lists what each does.

## Try the door on your machine

No cloud account, no cost: the published gateway image with pretend models, the admin UI and the request filter. You
need Docker with Compose, and a copy of the repository at the release:

```bash
git clone --branch v1.1.3 https://github.com/fluxorsoft/onedoorai.git
cd onedoorai/local && docker compose up -d
```

| Address | What it is |
|---|---|
| `http://127.0.0.1:4000/ui/` | LiteLLM's admin UI. User `admin`, password `sk-local-admin` |
| `http://127.0.0.1:4001` | The door: what apps call, behind the request filter |

The Compose runs a database, an admin service and the gateway, from
[local/compose.yaml](https://github.com/fluxorsoft/onedoorai/blob/v1.1.3/local/compose.yaml). Its two pretend models,
`orders-fast` and `support-chat`, answer with fixed text, cost nothing and need no account
([local/config.yaml](https://github.com/fluxorsoft/onedoorai/blob/v1.1.3/local/config.yaml)). The gateway writes a usage
record for every call, with `cloud` set to `local`.

## Make a call

Make a key in the admin UI, then call the door with it, the same way an app would:

```bash
curl http://127.0.0.1:4001/v1/chat/completions \
  -H "Authorization: Bearer $LLM_KEY" -H "Content-Type: application/json" \
  -d '{"model": "support-chat", "messages": [{"role": "user", "content": "Hello"}]}'
```

Any OpenAI-compatible SDK works too:

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:4001/v1", api_key=key)
answer = client.chat.completions.create(model="support-chat", messages=[{"role": "user", "content": "Hello"}])
```

Send only standard chat fields, with text messages: others are refused with a 400 that names them. SDKs that add their
own fields (`metadata`, `store`, `extra_body`) must leave them out.
[apps/llm.py](https://github.com/fluxorsoft/onedoorai/blob/v1.1.3/apps/llm.py) is a whole client in 60 lines of
standard-library Python.

## What an app should do with each answer

| The app gets | It should |
|---|---|
| 400 `fields not allowed`, `not allowed`, `can be checked` | fix the request |
| 400 `blocked by` the guardrail | show the reason; not retry |
| 401, 403 | check its key and model name; not retry |
| 422 `budget_exceeded` | stop: the month's budget is spent |
| 429 | wait and retry |
| 5xx | wait and retry |
| an error inside a stream | treat the answer as incomplete |

Set the app's time limit above the failover time: the sum of `timeout_seconds` for the places it may try.
[The contract](reference/contract.md#2-errors) lists every error.

## Next

- [Concepts](concepts/index.md): the door, teams, keys, rules as files, guardrails, usage records, evaluation and
  adapters.
- [Deploy the Google Cloud edition](google-cloud/deploy.md): two regions, one private address, teams in their own
  projects.
- [Evaluate through the door with Inspect](evaluation/index.md), including on the local Compose.
