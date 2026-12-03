---
title: "Google Cloud edition"
description: "LiteLLM on Cloud Run in two regions behind one private address, each team in its own project, Model Armor on every message and answer."
---

# Google Cloud edition

One private address that every team in an organisation uses to call language models. A central team decides, per team,
which Google Cloud project pays, which models and places are allowed, what it may spend, and what happens when a place
is down. Terraform builds it, GitHub Actions delivers it, and checks prove it after every deploy. It runs LiteLLM on
Cloud Run.

![Architecture of the Google Cloud edition](../assets/images/1-architecture.png)

## What you get

- **One address for every team**, inside your network: a cross-region internal load balancer in front of Cloud Run in
  two regions, with automatic failover.
- **Each team in its own project.** Model calls run in, and are billed to, the team's own Google Cloud project, with its
  own quota.
- **Rules as files.** A model catalogue, and one file per team. A plan that breaks a rule stops and lists every reason.
- **[Model Armor](https://cloud.google.com/security/products/model-armor) on every message and every answer**, streamed
  or not. When it cannot check all of it, the call is refused.
- **No way round it.** A request filter in front of LiteLLM, only the inference paths, default URLs off, no internet
  route, and apps with no model access of their own.
- **Cost by team**, in LiteLLM and in BigQuery, without storing prompts or answers.
- **Keyless delivery** by GitHub Actions, and LiteLLM's image signature verified before every build.
- **Governed evaluation**, off until turned on: the eval gate in the runner job, inside the network, with write-once
  evidence in Cloud Storage.
- **The OneDoorAI dashboard**, off until turned on: read-only, behind Identity-Aware Proxy on the internal load
  balancer ([the dashboard](../dashboard/running.md#on-google-cloud)).

## What each part of Google Cloud does

| Part | Google Cloud |
|---|---|
| Runs the gateway in two regions behind one private address, with failover | Cloud Run, cross-region internal load balancer |
| Keeps the gateway's database and its counters | Cloud SQL (PostgreSQL), Memorystore (Redis) |
| Keeps keys and secrets; one team secret per team, readable only by that team's app | Secret Manager |
| Gives each app an identity with no model access of its own | Service accounts |
| Lets the gateway, and nothing else, call models in each team's own project | A custom role with `aiplatform.endpoints.predict` |
| Reaches models and the safety service privately, with no route to the internet | Private Service Connect, Private Google Access |
| Runs the safety check | Model Armor |
| Stores the usage record | Cloud Logging, copied to BigQuery |
| Delivers without stored passwords | GitHub Actions with workload identity federation |
| Signs people in to the dashboard | Identity-Aware Proxy |

## When something is down

![Failover](../assets/images/5-failover.png)

| | Measured on a real deployment |
|---|---|
| A region's gateway fails its readiness | traffic moved to the other region and back; 1 of 379 calls failed, during a 35-second database restart |
| A release that is not ready | never gets traffic; the old one keeps serving |
| The `eu` model location is cut off | the team with `eu, global` is served from `global`; the `eu`-only team gets an error and never leaves the EU |
| The first call to a dead location | waits for `timeout_seconds` (45), then the location rests for two minutes |
| The alert for it | open about four minutes after the first failure |

**Know these:**

- **There is one database.** While it is down, keys cannot be checked and calls are refused. See
  [a database copy](operations.md#a-database-copy-db_replica).
- **The `eu` location is reached through a private endpoint in an EU region.** A region outside the EU (London) depends
  on the EU one for it. For EU residency that survives a region, use two EU regions, for example `europe-west1` and
  `europe-west4`.
- **The gateway itself processes prompts in its own region**, and so does Model Armor. For strict EU processing, run
  both gateways in the EU.
- **Limits are counted in each region's Redis**, so 60 a minute can allow 120 across two regions. Budgets are in the
  database and written every 10 seconds, so a team can go slightly over.
- **If Redis fails, calls go on** and limits are counted per instance. There is an alert for it.

## Choose

!!! warning "The defaults are trial settings, not production settings"
    Left as they are, the settings build a trial: one database in one zone with no copy, Redis without a replica,
    a private certificate authority whose key is kept in the Terraform state, and the drift check and alerts off.
    Before real traffic, set the production column below, use your own certificates, and turn on `alert_email` and
    `drift_check`.

| Setting | Trial (the default) | Production |
|---|---|---|
| `size.db_tier`, `db_connections` | `db-g1-small`, 50 | `db-custom-2-7680`, 400 |
| `size.db_regional` | false | true: survives a zone |
| `size.redis_ha` | false | true |
| `size.gateway_maximum` | 3 | by load: each instance uses 5 database connections; the plan checks the sum |
| `certificate_ids` | none: a private CA is made (its key is in the Terraform state) | your Certificate Manager certificates, scope `ALL_REGIONS` |
| `deletion_protection` | set false for a trial | true (the default) |
| `drift_check`, `alert_email` | off | on |
| `regions` | two | two; both in the EU for EU residency |

**Single sign-on.** LiteLLM's own single sign-on is free for up to five users and an Enterprise feature beyond. Without
it: Cloud Run IAM already decides who reaches the admin service; Identity-Aware Proxy can put your identity provider in
front of it; or a small portal of your own can call LiteLLM's admin API for self-service. Teams do not need the UI: they
change files.

**Without LiteLLM's paid parts.** Safety rules per team, a record of admin changes, your own keys, keeping words, MCP
and agents are built without LiteLLM's paid parts.

## What it costs

List prices in pounds sterling (£), November 2026, London and Belgium, 730 hours, before tokens:

| | Trial | Production |
|---|---|---|
| Two gateways (1 vCPU, 4 GiB, always on) | £113 | £113 |
| Cloud SQL | £25 | £184 |
| Redis, two regions (1 GB; with replicas in production) | £57 | £97 |
| Load balancer, two regions | £58 | £58 |
| Private endpoints, admin service, logs, secrets, DNS (estimate) | £25 | £30 |
| **A month** | **about £280** | **about £480** |

Tokens are usually the larger part: 100,000 calls of 1,000 tokens in and 300 out on Gemini 3.5 Flash in `eu` are about
£350. Model Armor's first 2 million tokens a month are free, then about £0.08 per million. Usage records, budgets
and catalogue prices are in US dollars, as the providers bill.

## In this section

- [Deploy](deploy.md): the bootstrap, the deploy workflow, adding a team, who may do what.
- [The onboarding repository](onboarding.md): an organisation's settings, apart from the code.
- [OIDC agents and the key desk](oidc.md): agents by OIDC with no internet route, the key desk behind the internal
  load balancer, your own vLLM at a private endpoint (since 1.1.6).
- [Workflows: how they run](workflows.md): every onboarding workflow, keyless sign-in, and what each deploy action runs.
- [Running it](operations.md): keys, upgrades, the admin UI, alerts, budget alerts, the eval gate, a database copy.
- [Governance](governance.md), [the developers' door](developers.md), [agents and tools](agents.md),
  [cost reports](cost-reports.md).
- [Security and testing](security.md): the security model, and what was tested and what was not.
