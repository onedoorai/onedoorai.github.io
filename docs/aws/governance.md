---
title: "Governance and people on AWS"
description: "Agents by OIDC, the key desk, the developers' door, safety rules per team, keeping the words, your own KMS keys, a data perimeter, cost reports in PostgreSQL and the eval gate in the AWS edition of OneDoorAI."
---

# Governance and people on AWS

Everything on this page works as on [Google Cloud](../google-cloud/governance.md), from the same settings files. Each
part is off until the settings or the platform turn it on.

## Safety rules per team

A team's file may name a safety rule set from the catalogue (`safety:`). With `bedrock-guardrails` in `guardrails`,
the platform makes an Amazon Bedrock guardrail for each rule set a team uses, and a default one, each published as
version 1, as the Google Cloud edition makes its Model Armor templates. Levels map from the catalogue's: `LOW_AND_ABOVE`
is Bedrock's HIGH, `MEDIUM_AND_ABOVE` MEDIUM, `HIGH` LOW. You can still give your own guardrail as the default
(`bedrock_guardrail = { id, version }`).

The eval gate's judge key gets a guardrail of its own, the eval team's rules without the prompt-attack filter, because
the grading instructions are sent as the user's message. See [Security and testing](security.md#guardrails).

## Agents by OIDC

An agent signs in with its own identity instead of a copied key: list it in its team's file
(`agents: [{name, identity: {issuer, subject}, ...}]`), its issuer in the catalogue's `identity_issuers` with a
`door_audience`, and set `agent_issuers` on the platform. An hourly job publishes each issuer's public keys for the
door, which checks tokens against those only (the door still has no internet route; without published keys it answers
503 `identity_unavailable`). The issuer can be Amazon Cognito, an IAM Identity Center application, or any OIDC
provider. More in [Identity: agents and people](../concepts/identity.md).

If an agent's key exists but the agents' map was lost, the key step gives the agent a new key instead of leaving it
locked out.

## The key desk

On when the settings put members on it (`keydesk: true`): one small service at `keydesk.<domain>` where a person signs
in with their company identity and gets their own key, nothing else. It reads only the keys of members on the desk,
writes a write-once audit object for every retrieval and refusal to the evidence bucket (so it needs the eval gate's
bucket), and holds no master key or database address. About US$9 a month.

## The developers' door

`developer_door = {}`: the door again, at `dev.<domain>`, for coding tools (Codex CLI, Gemini CLI) with a person's own
key. The master key is refused there, and the usage records say door `developers`, so each person's spend shows in
the `usage_by_person_month` report. About US$36 a month at 1 vCPU and 2 GB. See [The developers'
door](../google-cloud/developers.md).

## Keeping the words, by choice

A team keeps the questions and answers of its calls only when the catalogue approves it (`capture.approved_teams`,
`max_days`) and its own file says so (`capture: {days: 30, readers: [...]}`). On AWS a reader is an IAM role or user.

The door writes one line per question and per answer for those teams only. A log router beside it takes those lines
out of the door's log stream, so they never reach CloudWatch Logs, and puts them in the bucket `<name>-words-<account>`,
one folder per team, deleted after the team's days and readable by its readers only. The door may write there, never
read. Deploy with `CAPTURE=on`. Nothing is made when no team keeps its words.

## Your own encryption keys (`kms_keys`)

`kms_keys = { "eu-north-1" = "arn:aws:kms:..." }`: your own KMS key encrypts the database, Redis, every secret (the
platform's, each team's key, and the secrets the key step makes while it runs), the records' buckets, the words and the
logs. The roles that read encrypted data may decrypt only through the service that holds it, and a team's app role only
through Secrets Manager. A key in another region is refused. US$1 a month a key plus US$0.03 per 10,000 requests.
Tested live: every one of those was encrypted with the test key.

## A data perimeter (`data_perimeter`)

`data_perimeter = true`: every VPC endpoint lets only your account's identities through, and S3, Secrets Manager, ECR,
Logs and STS reach only your account's resources. Bedrock's models belong to AWS, so its endpoint checks the caller
only, and ECR's image layers come from AWS's own bucket, allowed by name. Free. Tested live on all fourteen endpoints.

## Cost reports

The usage records are in PostgreSQL on AWS, with the same six report views as the Google Cloud edition has in BigQuery:
by team and day, by team and month (for chargeback), by model and place, by task, failures by kind, and by person and
month. Every deploy makes them, and only the read-only `usage_reader` role may read them: point Grafana, Metabase,
Amazon QuickSight or any SQL tool at them. None holds a question or an answer. See [Cost
reports](../google-cloud/cost-reports.md) for each view.

## The eval gate, scorecard and re-test

The same [governed evaluation](../evaluation/index.md) as on Google Cloud. Your onboarding repository's `evals.yml`,
`scorecard.yml` and `model-watch.yml` call the gateway's gate with `cloud: aws` (set the repository variable
`ONEDOORAI_CLOUD` to `aws`). The gate runs as a runner task inside your network, calls the models through the door with
the eval team's keys, and writes its evidence once to S3 with Object Lock. The dashboard reads the runs from there.

Tested live: a candidate model passed the gate, the guardrail scorecard stopped every attack with no false refusals,
and the retirement re-test of a model's replacement passed, all through the door on AWS.

## MCP tool servers and provider tools

A team's tool servers and provider tools in the settings are set on the AWS door as on Google Cloud, and so are the
database connections per door copy (`db_pool_per_task`) and the days LiteLLM keeps its own spend rows (`spend_log_days`).

## The admin record

Daily, the day's changes to teams, keys and models, written once to S3 with Object Lock, each record linked to the one
before ([Running it](operations.md#jobs-on-a-schedule)).
