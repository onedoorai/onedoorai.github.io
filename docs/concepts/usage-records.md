---
title: "Usage records"
description: "One record per call, with who, which model, where, tokens, cost and why it failed. Never the words."
---

# Usage records

Every call writes one usage record: one line, `message: "llm usage"`, field `llm_usage`. It never holds the question or
the answer.

| Field | What it says |
|---|---|
| `team`, `key`, `name`, `model` | who, with which key, which of the team's models, which provider model |
| `project`, `location` | where the model ran and was billed; for a `vllm` model (since 1.1.6), `location` is the catalogue's residency label |
| `input_tokens`, `output_tokens`, `cost_usd`, `seconds` | what it took |
| `cost_source` | where `cost_usd` comes from: `provider`, `configured` or `derived` (since 1.1.6, [below](#where-each-cost-comes-from)) |
| `cost_basis` | only when there is one: the inputs of a `derived` cost, or `"no price set"` (since 1.1.6) |
| `ok`, `error`, `error_code` | whether it succeeded, and why not |
| `filters` | for a guardrail's refusal, the filters it named (since 1.1.3) |
| `usage_known`, `usage_from`, `usage_estimate` | for a streamed answer the guardrail refused: whether its tokens and cost are known, and from where (since 1.1.4) |
| `prompt_injection` | only on the open edition's door: `off` when its prompt-injection classifier is off, else the classifier's model (since 1.1.5) |
| `task` | the task id from `X-Task-Id`, when given |
| `agent`, `acting_for` | the agent that called, and the person it acted for |
| `tool`, `tool_server` | for a tool server call, the tool and its server |
| `cloud`, `gateway`, `door` | where it ran: `gcp`, `vm` (the open edition) or `local`, `litellm`, and `apps` or `developers` |

[The contract](../reference/contract.md#6-the-usage-record) has every field with the record version that added it.

## Record schema 3

Since 1.1.6 the record's `schema` is 3. It adds `cost_source` and `cost_basis`; every version 2 field keeps its name,
type and meaning. A reader of version 2 ignores the version 3 fields. In BigQuery the log sink adds the new columns
itself: the first record that carries one can reach Cloud Logging before BigQuery has the column, and the BigQuery
reader reads only the columns the table has. PostgreSQL keeps the whole record as jsonb.

## Where each cost comes from

Every record says where its `cost_usd` came from, in `cost_source`:

| `cost_source` | Meaning |
|---|---|
| `provider` | the provider's published price (LiteLLM's price list), applied to the provider's reported tokens |
| `configured` | the catalogue's own token `price`; an Ollama or vLLM model with no price is `configured` at 0 with `cost_basis: "no price set"`, so budgets do not count it |
| `derived` | a vLLM model's GPU hour price divided by your estimate of tokens per hour: an estimate, never a bill. `cost_basis` carries the inputs: `{gpu_hour_usd, tokens_per_hour, estimated_on}` |
| null | no model was called (refused at the key or before the call) |

A derived price is set in the catalogue ([your own vLLM](../open-edition/own-models.md#cost)). The dashboard does not
show `cost_source` in 1.1.7: its costs add up every source alike, so read `cost_source` in the records themselves.

## Every call, also the failed ones

A failed call has one record (`ok: false`), whole or streamed, including a call the provider refused (a 429 when it is
over its limit) and a streamed answer the guardrail held and refused: the model was called, so the record carries its
tokens when the answer gave them. A streamed failure's record has the same shape as a whole one's. A call refused at the
key (401, 403) keeps its `task`, `agent` and `acting_for` (since 1.1.4).

## Real counts on refused streams

Since 1.1.4 the door asks the provider for its usage at the end of every streamed chat (`stream_options:
{"include_usage": true}`, added to the caller's own `stream_options`). So a streamed answer the guardrail refused is
recorded with the provider's own counts, thinking tokens included (`usage_from: "provider"`). A caller who did not ask
for usage never sees that chunk: the door takes it out of the answer. Only when no counts arrive is the held answer
counted with LiteLLM's local tokenizer after the refusal has gone (`usage_from: "tokenizer"`, `usage_estimate: true`:
an estimate that cannot see thinking tokens); `usage_known: false` with zeros when neither could count it.

## Where the records go

The line on standard output, always. In the Google Cloud edition, Cloud Logging copies it to BigQuery. Since 1.1.4 a
deployment can also send each record to PostgreSQL (`COST_SINK=postgres`): the same fields, written on a background
thread, so the database never holds up or fails a call ([adapters](adapters.md#postgresql-and-files-for-any-machine)).
The [open edition](../open-edition/index.md) writes its records to PostgreSQL this way.

## Cost by team, person and task

In the Google Cloud edition the record goes to Cloud Logging and is copied to BigQuery, and the deploy makes views over
it: by team and day, team and month, model and place, task, person, and failures by kind
([cost reports](../google-cloud/cost-reports.md)). For example, cost by team:

```sql
select jsonPayload.llm_usage.team, jsonPayload.llm_usage.project, jsonPayload.llm_usage.location,
       count(*) calls, round(sum(jsonPayload.llm_usage.cost_usd), 2) usd
from `my-gateway.llmgw_usage.run_googleapis_com_stdout`
where jsonPayload.llm_usage.ok group by 1, 2, 3 order by usd desc
```

## Task ids

A call may carry `X-Task-Id: <id>` (1 to 64 letters, digits and `. _ : -`). The record keeps it as `task`, so one task's
calls and cost can be found together: an agent's task, an evaluation run, or one sample of an evaluation. It is never
used for access.

## The words, only by choice

Keeping the words is a separate, reviewed choice for an approved team only, written to that team's own project and
deleted after a set number of days ([governance](../google-cloud/governance.md#keeping-the-words-by-choice)).
