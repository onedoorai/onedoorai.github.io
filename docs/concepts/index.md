---
title: "The door"
description: "What the door is, what an app sees, and how a request is checked on its way through."
---

# The door

The door is one private address that every team in an organisation uses to call language models. Behind it runs
LiteLLM, with a request filter in front of it and a guardrail around every call. Both example apps in the repository
call **the same address, the same path and the same request**: the key decides everything else.

![One address, many teams](../assets/images/2-many-teams.png)

## What an app sees

One address, the OpenAI request format, and a key per team sent as `Authorization: Bearer <key>`:

| Path | What it does |
|---|---|
| `POST /v1/chat/completions` | chat, whole or streamed; text messages and the app's own functions as tools |
| `POST /v1/embeddings` | embeddings of text |
| `GET /v1/models` | the team's models only |

Anything else is `404`. Query strings, compressed bodies and fields outside the list are refused before the gateway
sees them. [The contract](../reference/contract.md) lists every path, every error and every field.

## How a request is checked

![How a request is checked](../assets/images/4-request.png)

1. **The request filter** sees the raw request first. It allows only known paths, fields and headers, and passes on a
   rebuilt body. It is a filter of its own, in front of LiteLLM, because a LiteLLM hook sees the body only after
   LiteLLM has changed it, and because LiteLLM before 1.111.0 accepted a project and a place in the request: without
   the filter, one team's key was served from another team's project.
2. **The key** names the team, its models, its budget and its limits. A team's key cannot name another team's model.
3. **The guardrail** reads every message the caller sends, and the whole answer, before either goes on. If it cannot
   check all of it, the call is refused. [Guardrails](guardrails.md) says how.
4. **The model** runs in the team's own place and is billed to the team, in the order of places the team's file allows.
5. **The usage record** is written: one line per call, never the words. [Usage records](usage-records.md).

## What a request may hold

Text, and the app's own functions as tools. Pictures, sound and files are refused, as the guardrail is shown text here;
so are the provider's own tools (web search, opening an address, running code), which act from the provider's side,
outside the door's network. A catalogue may allow a provider tool for a named team, with a reason
([agents and tools](../google-cloud/agents.md#the-providers-own-tools)).

**Streaming.** Because the whole answer is checked, a streamed answer on the apps' door arrives at once, after the
check. That is the price of checking answers: text already sent cannot be taken back.

## No way round it

The door is only useful if apps cannot go round it. In the Google Cloud edition: apps have no model access of their own
(an app that calls the model API with its own identity gets a 403), the gateway's identity may only call models, the
network has no route to the internet, and only the inference paths are open. [Security and
testing](../google-cloud/security.md) has the details.

## Two doors

The **apps' door** is for applications and agents. The Google Cloud edition can also run a **developers' door** for
coding tools such as Codex CLI and Gemini CLI, with a key and a budget for each person
([the developers' door](../google-cloud/developers.md)); since 1.1.6 the open edition can run it too (the `developer`
profile). Since 1.1.6 a person can also get their own key from the key desk by signing in, and an agent can sign in with
its own OIDC identity ([identity: agents and people](identity.md)).
