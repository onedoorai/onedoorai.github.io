---
title: "AWS edition"
description: "OneDoorAI on AWS: LiteLLM on ECS Fargate behind a private HTTPS address, Amazon Bedrock models through the door's own role, keys in Secrets Manager, write-once records in S3, no internet route, and every feature of the Google Cloud edition."
---

# AWS edition

New in 1.1.8. The same door, rules, keys, usage records and eval gate as the Google Cloud and open editions, built on
AWS's own services, feature for feature with the Google Cloud edition. Private subnets only, two availability zones,
and a second region with failover when you want one. Terraform builds it, one script or a GitHub workflow delivers it,
and the settings files are the same as on the other editions, with `cloud: aws` in a team's file.

## What you get

- **One private address for every team**: `https://door.<domain>/v1`, an internal Application Load Balancer in front of
  the door on ECS Fargate, two copies in two zones.
- **Amazon Bedrock models with no key anywhere.** The door calls Bedrock with its own task role, which may call only the
  catalogue's models, in the regions you allow. Apps have no model access of their own.
- **Keys in AWS Secrets Manager**, one secret per team. The team's app role may read the current key only, never an old
  one, so a retired key opens nothing.
- **Rules as files.** The same catalogue and team files. A plan that breaks a rule stops and lists every reason.
- **Guardrails on every message and answer**, streamed or not. The open guards (a rule check and Presidio) by default,
  and [Amazon Bedrock Guardrails](https://aws.amazon.com/bedrock/guardrails/) when you choose it, with one guardrail per
  team safety rule set.
- **No way round it.** No internet gateway and no NAT for the door: it reaches Bedrock, Secrets Manager, logs and
  images through VPC endpoints only.
- **Cost by team**, in LiteLLM and in a usage record per call in PostgreSQL, without storing prompts or answers, with
  [cost report views](governance.md#cost-reports) ready to query.
- **The eval gate, the guardrail scorecard and the retirement re-test**, run from your onboarding repository as on
  Google Cloud, with the evidence written once to S3 with Object Lock.
- **Agents and people with their own identity**: agents sign in by OIDC, people get their own key from the key desk,
  and coding tools use the developers' door ([Governance and people](governance.md)).
- **Your own encryption keys and a data perimeter**, when you choose them.
- **A second region with failover**, an upgrade lane for new LiteLLM releases, and a database copy you can promote
  ([Running it](operations.md)).
- **Keyless delivery** from GitHub Actions, with the account number masked in the logs.
- **The OneDoorAI dashboard**, off until turned on: read-only, behind your own identity provider
  ([the dashboard on AWS](dashboard.md)).

## What each part of AWS does

| Part | AWS |
|---|---|
| Runs the door (what apps call) in two zones behind one private address | ECS on Fargate, internal Application Load Balancer (HTTPS) |
| Runs the admin service, LiteLLM's schema step and the runner (settings, keys, eval gate, budgets, admin record) | ECS services and tasks |
| Keeps the gateway's database, its counters and the usage records | RDS PostgreSQL 16 (a standby in a second zone when chosen), ElastiCache Redis (TLS and AUTH) |
| Keeps keys and secrets; a team's app reads its own current key only | Secrets Manager, IAM roles |
| Calls models, the catalogue's only, with no key | Amazon Bedrock, through the door's task role |
| Runs the cloud safety check, when chosen | Amazon Bedrock Guardrails |
| Keeps the evidence and the admin record so they cannot be changed or deleted | S3 with Object Lock |
| Keeps a team's words, when the catalogue approves it | S3, written by a log router beside the door, never through CloudWatch Logs |
| Reaches AWS services privately, with no route to the internet | VPC endpoints (Bedrock, Secrets Manager, Logs, ECR, STS, S3) |
| Starts the checks on time | EventBridge Scheduler |
| Raises alarms (errors, an unhealthy door copy, database storage, a team at 80% of its budget) | CloudWatch, SNS e-mail |
| Moves the door to the second region when the first has no healthy copy | Route 53 failover records |
| Encrypts with your own keys, when chosen | AWS KMS |
| Delivers without stored passwords | GitHub Actions with OIDC |
| Signs people in to the dashboard and the key desk, and checks agents' tokens | your identity provider (OIDC); one NAT gateway for the services that must reach it |

OneDoorAI owns the door, not the roads to it. Teams' apps may run in other VPCs, accounts or regions and reach the door
through your own networking (peering, Transit Gateway, PrivateLink). You list the address ranges allowed to call it
(`app_cidrs`). What an app needs is the door's address, its certificate authority and its team's key.

## The editions side by side

| | Google Cloud | AWS | Open edition |
|---|---|---|---|
| Models | Vertex AI (Gemini, partner models) | Amazon Bedrock | Gemini API, Ollama, vLLM, any LiteLLM provider |
| Cloud guardrail | Model Armor | Bedrock Guardrails | (open guards) |
| Open guards | rules, Presidio | rules, Presidio | rules, Presidio, the classifier |
| Keys | Secret Manager | Secrets Manager | files |
| Usage records | BigQuery | PostgreSQL (RDS) | PostgreSQL |
| Evidence and admin record, write-once | Cloud Storage with a retention lock | S3 with Object Lock | files or S3-compatible storage |
| Agents by OIDC, key desk, developers' door | yes | yes | yes |
| Keeping the words | yes | yes | not yet |
| Own encryption keys, data perimeter | CMEK, VPC Service Controls | KMS, endpoint policies | your machine |
| Second region with failover, upgrade lane | yes | yes | one machine |
| Dashboard sign-in | IAP | oauth2-proxy and your provider | oauth2-proxy and your provider |
| Keyless deploy from GitHub | workload identity federation | GitHub OIDC role | |

## What it costs

List prices in Europe (Stockholm), checked on 2026-12-16. While it is up, at the defaults, about **US$0.35 an hour**
(about US$8.40 a day), before model tokens.

| Item | Price | At the defaults |
|---|---|---|
| Fargate | $0.0445 per vCPU-hour, $0.0049 per GB-hour | door 2 x (1 vCPU, 3 GB) $0.118/h; admin $0.032/h; the runner only while it runs |
| VPC interface endpoints | $0.0105 per endpoint per zone per hour | 6 endpoints in 2 zones: $0.126/h, the largest item |
| Load balancer | $0.02394/h plus $0.0076 per LCU-hour | about $0.031/h |
| RDS PostgreSQL (db.t4g.micro) | $0.016/h | plus about $2.30 a month for 20 GB; twice the price with a standby |
| ElastiCache (cache.t4g.micro) | $0.016/h | |
| Secrets Manager | $0.40 per secret per month | 6 platform secrets and one per team key |
| Models | Amazon Nova Micro $0.038 / $0.152, Nova Lite $0.065 / $0.26 per million input / output tokens | pennies for a test |

What the switches add, each off by default:

| Switch | About |
|---|---|
| The dashboard | US$0.10 an hour ([details](dashboard.md#what-it-costs)) |
| A second region | US$0.30 an hour, plus two health checks and the replicated secrets ([details](operations.md#a-second-region-with-failover)) |
| The key desk | US$9 a month |
| The developers' door | US$36 a month |
| Agents by OIDC | US$1 a month for the hourly key job, and the NAT gateway it uses |
| Your own KMS key | US$1 a month a key, plus US$0.03 per 10,000 requests |
| Keeping the words | S3 at list price, pennies for most teams |
| The data perimeter | free |

There is no licence fee: OneDoorAI is Apache-2.0. Tear a test platform down the same day.

## Know these

- **Failover takes about four minutes.** With a second region, the door moves when the first region has no healthy door
  copy, but it takes about four minutes, against seconds on Google Cloud. [Why, and the faster option not
  taken](operations.md#why-about-four-minutes).
- **The second region was tested in one region.** The test account allowed one AWS region, so the second stack ran
  beside the first in Stockholm, in its own network. Failover, the database copy and the upgrade lane were proven live;
  the delay between regions and the copying of secrets and images to another region were not.
- **Model calls stay in the regions you allow** (`bedrock_regions`; the default lists EU regions). A cross-region
  inference profile such as `eu.amazon.nova-micro-v1:0` may serve a call from any EU region in it.
- **Bedrock Guardrails read the caller's words.** On requests the guardrail reads the end user's and tools' messages,
  not your app's own system prompt; Bedrock masks personal data in answers only. See
  [Security and testing](security.md#guardrails).
- **Without a standby, there is one database.** While it is down, keys cannot be checked and calls are refused.
  `db_multi_az = true` keeps a standby copy in the other zone.

## Next

- [Deploy](deploy.md): bootstrap, settings, one script or the GitHub workflow, and tearing down.
- [Running it](operations.md): jobs and alarms, the second region and failover, the database copy, the upgrade lane.
- [Governance and people](governance.md): agents, the key desk, the developers' door, keeping the words, own keys and
  the perimeter, cost reports, the eval gate.
- [The dashboard on AWS](dashboard.md): sign-in with your own identity provider, what it makes and costs.
- [Security and testing](security.md): who can reach what, and what was tested live on AWS.
