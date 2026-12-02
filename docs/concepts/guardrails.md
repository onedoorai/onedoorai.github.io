---
title: "Guardrails"
description: "Every message and every answer checked before it goes on, or the call is refused."
---

# Guardrails

## The safety rule

Every message the caller sends (all roles, tool calls and results, the tools and the response format), embeddings input,
and every answer (text, tool calls and reasoning, whole or streamed) is checked before it goes on. A request too long to
be checked whole is refused. If the check cannot run, or did not run fully, the call is refused.

The core fails closed for every guardrail adapter: a raise, a timeout or an incomplete check refuses the call.

## Two editions, one rule

| Edition | Guardrail | Read |
|---|---|---|
| Google Cloud | Model Armor, through a guardrail of OneDoorAI's own | below |
| Open (since 1.1.5) | the open guardrail: a rule check, Presidio and, when chosen, a prompt-injection classifier | [the open guardrail](../open-edition/guardrail.md) |

Both fail closed, hold streamed answers until checked, refuse with the same shape of message, and answer `503
guardrail_unavailable` when a check cannot be asked. The measurements behind the open guardrail's defaults, and lessons
that apply to any guardrail, are in [guardrail findings](../open-edition/guardrail-findings.md).

## What the guardrail reads

The Google Cloud edition's guardrail is [Model Armor](https://cloud.google.com/security/products/model-armor), through
a guardrail of OneDoorAI's own. LiteLLM's own Model Armor guardrail (1.108.15) shows Model Armor only the last block of
user messages, and takes a check that was skipped for a pass. OneDoorAI's is a small class on top of it:

| | Read by the guardrail |
|---|---|
| Sent | every message (system, developer, user, assistant, tool), tool calls, the app's tools, the response format, stop words, embeddings input |
| Answered | the text, the model's reasoning, and tool calls, as one |

The call is refused when Model Armor cannot be reached, when it did not run or skipped any filter, or when the request
is longer than 120,000 characters (`ARMOR_MAX_CHARACTERS`): Model Armor skips its injection check above 65,536 tokens.
If a LiteLLM upgrade changes the class this guardrail stands on, the gateway does not start until someone has looked.

## A refusal names the filters

A refusal is a 400 that names the guardrail and the filters that matched, or why the check did not count, in brackets
after the words `blocked by`; never the words that matched:

```
Content blocked by Model Armor (modelarmor: sdp, pi_and_jailbreak)
Response blocked by Model Armor (modelarmor: rai.dangerous)
Content blocked by Model Armor (modelarmor: a filter was not run)
```

An app should show the message and not parse more than the word `blocked`. An evaluation can count refusals by filter.
The usage record keeps the filters too, in its `filters` field.

On the open edition the refusal has the same shape and names the layer:

```
Content blocked by rules (rules: card_number)
Content blocked by presidio (presidio: CREDIT_CARD)
Content blocked by classifier (classifier: prompt_injection)
```

## When the guardrail cannot be asked

Since 1.1.4, when the guardrail is unreachable, failing or too slow, the door refuses the call at once with `503` and
the error type `guardrail_unavailable`, on questions, answers and streamed answers alike:

```
Content blocked by Model Armor (modelarmor: guardrail_unavailable)
```

The call is still refused, never let through. The status code tells it apart from a match (`400`) without parsing
words: an app should wait and retry later, and the eval gate does not retry it but records the run as an `error` that
names the unavailable guardrail. (1.1.3 answered `500` here.)

## Rules per team

Named rule sets in the catalogue, chosen by a team, change the guardrail's levels for that team's questions and answers
([governance](../google-cloud/governance.md#safety-rules-per-team)). A rule set changes the levels; it cannot turn the
guardrail off.

## Tool traffic

With `check_tool_traffic`, the guardrail also reads each tool call's name and arguments before the call goes on, and the
tool's answer before it comes back ([agents and tools](../google-cloud/agents.md#checking-tool-traffic-on-the-way-check_tool_traffic)).

## Measuring it

The guardrail scorecard, an Inspect task, sends attacks and normal questions through the door and counts attacks
stopped and false refusals, with the filters that refused ([the scorecard](../evaluation/scorecard.md)).

!!! note "A guardrail lowers the risk of a trick; it does not remove it"
    Give apps and their tools only what they need.
