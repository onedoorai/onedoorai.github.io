---
title: "AWS edition"
description: "OneDoorAI on AWS: LiteLLM on ECS Fargate behind a private HTTPS address, Amazon Bedrock models through the door's own role, keys in Secrets Manager, write-once records in S3, and no internet route."
---

# AWS edition

The same door, rules, keys, usage records and eval gate as the Google Cloud and open editions, built on AWS's own
services. One region, two availability zones, private subnets only. Terraform builds it, one script or a GitHub workflow
delivers it, and the settings files are the same as on the other editions, with `cloud: aws` in a team's file.

## What you get

- **One private address for every team**: `https://door.<domain>/v1`, an internal Application Load Balancer in front of
  the door on ECS Fargate, two copies in two zones.
- **Amazon Bedrock models with no key anywhere.** The door calls Bedrock with its own task role, which may call only the
  catalogue's models, in the regions you allow. Apps have no model access of their own.
- **Keys in AWS Secrets Manager**, one secret per team. The team's app role may read the current key only, never an old
  one, so a retired key opens nothing.
- **Rules as files.** The same catalogue and team files. A plan that breaks a rule stops and lists every reason.
- **Guardrails on every message and answer**, streamed or not. The open guards (a rule check and Presidio) by default,
  and [Amazon Bedrock Guardrails](https://aws.amazon.com/bedrock/guardrails/) when you choose it.
- **No way round it.** No internet gateway and no NAT: the door reaches Bedrock, Secrets Manager, logs and images
  through VPC endpoints only. (With the dashboard on, only its sign-in proxy gets a way out, to your identity
  provider.)
- **Cost by team**, in LiteLLM and in a usage record per call in PostgreSQL, without storing prompts or answers.
- **Write-once records.** The eval gate's evidence and the daily admin record go to S3 buckets with Object Lock.
- **Keyless delivery** from GitHub Actions: a deploy role that only your repository's `gateway` environment may take.
- **Checks on a schedule**: the drift check, budget levels and the admin record, started by EventBridge Scheduler.
- **The OneDoorAI dashboard**, off until turned on: read-only, behind oauth2-proxy and your own identity provider
  ([the dashboard on AWS](dashboard.md)).

## What each part of AWS does

| Part | AWS |
|---|---|
| Runs the door (what apps call) in two zones behind one private address | ECS on Fargate, internal Application Load Balancer (HTTPS) |
| Runs the admin service, LiteLLM's schema step and the runner (settings, keys, eval gate, budgets, admin record) | ECS services and tasks |
| Keeps the gateway's database, its counters and the usage records | RDS PostgreSQL 16, ElastiCache Redis (TLS and AUTH) |
| Keeps keys and secrets; a team's app reads its own current key only | Secrets Manager, IAM roles |
| Calls models, the catalogue's only, with no key | Amazon Bedrock, through the door's task role |
| Runs the cloud safety check, when chosen | Amazon Bedrock Guardrails |
| Keeps the evidence and the admin record so they cannot be changed or deleted | S3 with Object Lock |
| Reaches AWS services privately, with no route to the internet | VPC endpoints (Bedrock, Secrets Manager, Logs, ECR, STS, S3) |
| Starts the checks on time | EventBridge Scheduler |
| Raises alarms (errors, an unhealthy door copy, database storage, a team at 80% of its budget) | CloudWatch, SNS |
| Delivers without stored passwords | GitHub Actions with OIDC |
| Signs people in to the dashboard, when chosen | oauth2-proxy with your identity provider (OIDC), one NAT gateway for it |

OneDoorAI owns the door, not the roads to it. Teams' apps may run in other VPCs, accounts or regions and reach the door
through your own networking (peering, Transit Gateway, PrivateLink). You list the address ranges allowed to call it
(`app_cidrs`). What an app needs is the door's address, its certificate authority and its team's key.

## What it costs

List prices in Europe (Stockholm), checked on 2026-12-16. While it is up, at the defaults, about **US$0.35 an hour**
(about US$8.40 a day), before model tokens.

| Item | Price | At the defaults |
|---|---|---|
| Fargate | $0.0445 per vCPU-hour, $0.0049 per GB-hour | door 2 x (1 vCPU, 3 GB) $0.118/h; admin $0.032/h; the runner only while it runs |
| VPC interface endpoints | $0.0105 per endpoint per zone per hour | 6 endpoints in 2 zones: $0.126/h, the largest item |
| Load balancer | $0.02394/h plus $0.0076 per LCU-hour | about $0.031/h |
| RDS PostgreSQL (db.t4g.micro) | $0.016/h | plus about $2.30 a month for 20 GB |
| ElastiCache (cache.t4g.micro) | $0.016/h | |
| Secrets Manager | $0.40 per secret per month | 6 platform secrets and one per team key |
| Models | Amazon Nova Micro $0.038 / $0.152, Nova Lite $0.065 / $0.26 per million input / output tokens | pennies for a test |

The dashboard, when on, adds about US$0.10 an hour ([its costs](dashboard.md#what-it-costs)). There is no licence fee:
OneDoorAI is Apache-2.0. Tear a test platform down the same day.

## Know these

- **One region.** The door runs in two zones of one region. Unlike the Google Cloud edition, which runs in two regions
  with failover, there is no second region; a whole-region outage stops the door until the region is back.
- **There is one database.** While it is down, keys cannot be checked and calls are refused. `db_multi_az = true` keeps
  a standby copy in the other zone, at about twice the database's price.
- **Model calls stay in the regions you allow** (`bedrock_regions`; the default lists EU regions). A cross-region
  inference profile such as `eu.amazon.nova-micro-v1:0` may serve a call from any EU region in it.
- **Bedrock Guardrails masks personal data in answers only.** A question holding an email address passes when the
  guardrail masks emails; an answer holding one is refused, because the door never passes on words it did not write.
  To refuse a type in questions too, set it to block. See [Security and testing](security.md).

## Not in the AWS edition

These run on Google Cloud (and some on the open edition), not on AWS:

- Agents and people signing in with their own OIDC identity, and the key desk.
- The developers' door.
- Cost reports in BigQuery, and keeping the words of a team's calls (capture).
- The guardrail scorecard and the retirement re-test as scheduled jobs.

## Next

- [Deploy](deploy.md): bootstrap, settings, one script or the GitHub workflow, and tearing down.
- [The dashboard on AWS](dashboard.md): sign-in with your own identity provider, what it makes and costs.
- [Security and testing](security.md): who can reach what, and what was tested live on AWS.
