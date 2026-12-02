---
title: "Teams and keys"
description: "Each team in its own project with its own models, budget and limits, and keys that only the team's app can read."
---

# Teams and keys

## A team

A team is one file. It names who owns it, where its model calls run and are billed, which models it may use and in
which places, its budget, its limits and its keys. In the Google Cloud edition each team has its own project: its model
calls run there, are billed there, and use that project's quota.

| | Orders team | Support team |
|---|---|---|
| Address | `https://llm.internal.example.com` | the same |
| Request | `POST /v1/chat/completions` | the same |
| Project used and billed | its own | its own |
| Key | in a secret in its own project, readable only by its app | the same, in its own project |
| Models | `orders-fast`, `orders-backup` | `support-chat` |
| Residency | `eu` only | `eu`, then `global` (approved in the catalogue) |
| When `eu` is down | another model in `eu`, then an error | the same model in `global` |
| Budget and limits | its own | its own |

The team calls its models by its own names (`support-chat`). The catalogue maps them to the provider's model and the
places it may run. [Rules as files](rules-as-files.md) shows a whole team file.

## Keys

- **A key per team**, made by the key step, never by Terraform: its value is written to the team's secret and nowhere
  else. Only the team's app identity can read that secret.
- **Keys expire** after the team's `key_days`. Rotation has no gap: `keys: [1, 2]`, deploy, restart the app (it now
  reads key 2), then `keys: [2]`. Both work in between; the old one answers 401 at the end. In an onboarding repository
  a weekly workflow proposes each rotation step as a pull request.
- **A key per person** on the developers' door, named `<team>.<handle>`, in a secret only that person can read, with a
  daily limit and a monthly share of the team's budget ([the developers' door](../google-cloud/developers.md)).
- **A key per agent**, named `<team>~<name>`, with its own budget, limits and stop switch. An agent may send a signed
  identity token instead of a key ([agents and tools](../google-cloud/agents.md)).
- **Eval keys** for the eval team (candidate, retest, judge, red team), made by the key step and readable by the runner
  only ([governed evaluation](governed-evaluation.md)).

Keys are never in Terraform state or plans. When a key is removed, the key step also disables the secret versions that
held it, so its value can no longer be read.

## Keys that follow the team file

A key's model list is the team's models when the key is made. Since 1.1.4, `keys_follow_team: true` in the catalogue
(off by default, any settings schema) makes the key step keep every existing team, person and agent key in step with
the team file on every deploy: a model given to the team (by an approval, say) reaches its existing keys, and one taken
away leaves them, with no new key. The step's line for each key says what it `added` and `taken_away`.

- Candidates and withdrawn models never go on these keys.
- No key is ever given an empty list (LiteLLM reads an empty list as every model): a key the team file leaves with no
  model to call is left as it is, and the line says so.
- An agent key keeps its metadata. Eval keys and keys made by hand are not touched.
- A plan (`MODE=plan`) reports a key out of step as a difference.

Without the switch, keys keep the models they were made with, as since 1.1.

## Budgets and limits

Each team has a monthly budget and request and token limits per minute. A call over the budget gets `422`
(`budget_exceeded`); a call over a limit gets `429`. Budgets are kept in the gateway's database and written every 10
seconds, so a team can go slightly over. Limits are counted per region, so 60 a minute can allow up to 120 across two
regions.

## Who may do what

![Every secret and identity](../assets/images/6-secrets.png)

The identities of the Google Cloud edition, and what each may do in the gateway project and in a team's project, are
in [the deploy guide](../google-cloud/deploy.md#who-may-do-what).
