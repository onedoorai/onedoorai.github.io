---
title: "Settings"
description: "The fields of the catalogue, a team file and the platform's settings, with where each is explained."
---

# Settings

Three kinds of file hold an organisation's settings, usually in its [onboarding repository](../google-cloud/onboarding.md):

| File | Written by | Holds |
|---|---|---|
| `settings/catalogue.yaml` | the platform team, with security | approved models and places, residency rules, limits, and the shared rule sets |
| `settings/teams/<team>.yaml` | the platform team; the team's owner approves | one team: its project, models, budget, limits, keys, people, agents and tools |
| `settings/platform.json` | the platform team | the Google Cloud edition's switches (or `PLATFORM_TFVARS`); on AWS, `platform.tfvars` ([deploy on AWS](../aws/deploy.md#2-settings)) |

The [open edition](../open-edition/settings.md) reads the same catalogue and team files (every team with `cloud: vm`);
its own switches are environment settings in `open/.env`.

Every rule is checked by the plan on every pull request. The rules themselves are in
[core/settings](https://github.com/fluxorsoft/onedoorai/tree/v1.1.8/core/settings), and the
[example settings](https://github.com/fluxorsoft/onedoorai/tree/v1.1.8/settings/example) are a working starting point.

## The catalogue

| Field | Meaning | Read |
|---|---|---|
| `schema` | the settings version; the gateway refuses settings newer than it reads | [settings versions](contract.md#8-settings-versions) |
| `models.<model>` | an approved model: `locations`, `review_by` (the plan fails after it), `timeout_seconds` (then the next place is tried) | [rules as files](../concepts/rules-as-files.md#the-catalogue) |
| `models.<model>` (schema 3) | `status`, `suites`, `replaced_by`, `price`, `context_length`, `output_tokens`, `stale_until` | [settings versions](contract.md#8-settings-versions) |
| `residency` | named rules of places; `approved_teams` for leaving the default | [rules as files](../concepts/rules-as-files.md#the-catalogue) |
| `limits` | `max_monthly_usd`, `max_key_days`: no team may ask for more | [rules as files](../concepts/rules-as-files.md#the-catalogue) |
| `key_maker` | who picks a key's value: `litellm` (the default for schema 2) or `terraform` | [keys](../google-cloud/operations.md#keys) |
| `keys_follow_team` | `true` keeps existing keys' model lists in step with the team file on every deploy (since 1.1.4, off by default, any schema) | [teams and keys](../concepts/teams-and-keys.md#keys-that-follow-the-team-file) |
| `safety` | named guardrail rule sets a team may choose | [governance](../google-cloud/governance.md#safety-rules-per-team) |
| `capture` | `approved_teams` and `max_days` for keeping the words | [governance](../google-cloud/governance.md#keeping-the-words-by-choice) |
| `tools` | the coding tools of the developers' door, and the model names each asks for | [the developers' door](../google-cloud/developers.md#2-the-catalogue-lists-the-tools) |
| `tool_servers` | tool servers (MCP) by name and address | [agents and tools](../google-cloud/agents.md#tool-servers-mcp) |
| `provider_tools` | provider tools a team may ask for, each with a reason, a residency note and a price | [agents and tools](../google-cloud/agents.md#the-providers-own-tools) |
| `evals` (schema 3) | the eval team, its judge, named suites, `changed` and `stale_days` | [governed evaluation](../evaluation/gate.md) |
| `adapters` (schema 3) | the adapter of each kind, by name: `model_provider`, `guardrail`, `identity`, `cost_sink`, `evidence_store`, and `key_store` (since 1.1.5) | [adapters and levels](../concepts/adapters.md) |
| `identity_issuers` | (since 1.1.6) the OIDC issuers agents and people may sign in with: `name`, `issuer`, `door_audience`, `keydesk_audience`, and optionally `jwks_uri`, `algorithms`, `leeway`, `kind`, `single_tenant`, `allowed_groups` | [identity](../concepts/identity.md#agents-with-an-oidc-identity) |
| `key_desk` | (since 1.1.6) `key_days`: how long a key-desk member's key lasts, 1 to 30 days, 7 when left out | [the key desk](../concepts/identity.md#people-and-the-key-desk) |
| `models.<model>` with `provider: vllm` | (since 1.1.6) `endpoint`, `served_name`, `licence` (required), `key_env`, `price` (configured or derived) | [your own vLLM](../open-edition/own-models.md#the-catalogue) |

## A team file

| Field | Meaning | Read |
|---|---|---|
| `cloud` | `vm` for a team on the open edition (since 1.1.5): no cloud project or service account; `aws` for a team on the AWS edition: its keys under `onedoorai/<team>/`, read by its app role, and Bedrock models | [open edition settings](../open-edition/settings.md#a-team-on-the-vm-cloud-vm), [deploy on AWS](../aws/deploy.md#2-settings) |
| `owner` | who owns the team, and is told about its budget | [rules as files](../concepts/rules-as-files.md#a-team-file) |
| `project` | where its model calls run and are billed; one team per project | [teams and keys](../concepts/teams-and-keys.md) |
| `residency` | a residency rule from the catalogue | [rules as files](../concepts/rules-as-files.md#a-team-file) |
| `models.<name>` | the team's name for a model: `model`, `locations` (tried in order), `fallback`; with schema 3, `suite` and `stale_until` | [rules as files](../concepts/rules-as-files.md#a-team-file) |
| `budget_monthly_usd`, `limits` | the month's budget, and `rpm` and `tpm` | [teams and keys](../concepts/teams-and-keys.md#budgets-and-limits) |
| `keys`, `key_days` | the team's key numbers, and their life | [teams and keys](../concepts/teams-and-keys.md#keys) |
| `app_service_account` | the only identity that can read the team's key | [deploy](../google-cloud/deploy.md#who-may-do-what) |
| `network` | the team's region and range; leave out when the project already reaches the gateway | [rules as files](../concepts/rules-as-files.md#a-team-file) |
| `restart` | services the deploy restarts when the team's key changes | [keys](../google-cloud/operations.md#keys) |
| `safety`, `capture` | the team's guardrail rule set, and keeping its words | [governance](../google-cloud/governance.md) |
| `members`, `member_monthly_usd`, `developer_tools`, `tool_models` | people on the developers' door, their budgets, their tools and the names those ask for | [the developers' door](../google-cloud/developers.md#3-a-team-file-lists-its-people-and-tools) |
| `agents` | agents with their own identity, budget, limits, task cap, tools and stop switch | [agents and tools](../google-cloud/agents.md#an-agent-in-a-team-file) |
| `agents[].identity: {issuer, subject}`, `agents[].models` | (since 1.1.6) an agent by OIDC, named by issuer and subject, with the models it may use (required); `stopped: true` keeps it stopped | [identity](../concepts/identity.md#agents-with-an-oidc-identity) |
| `members[].identity: {issuer, subject}`, `keydesk` | (since 1.1.6) how the key desk matches a person, and whether a member (or, on the team, every member) is on the key desk | [the key desk](../concepts/identity.md#people-and-the-key-desk) |
| `tool_servers`, `provider_tools` | the tool servers and provider tools the team may use | [agents and tools](../google-cloud/agents.md) |
| `eval_keys` (schema 3, the eval team) | candidate, retest, judge and red-team keys | [settings versions](contract.md#8-settings-versions) |

## The platform's settings

The Google Cloud edition's switches are the variables of
[clouds/gcp/platform/variables.tf](https://github.com/fluxorsoft/onedoorai/blob/v1.1.8/clouds/gcp/platform/variables.tf),
each off unless set. The main ones:

| Switch | What it does | Read |
|---|---|---|
| `domain`, `regions`, `primary_region`, `certificate_ids` | the one private name, the gateway regions, and its certificates | [choose](../google-cloud/index.md#choose) |
| `size`, `deletion_protection` | trial or production sizes | [choose](../google-cloud/index.md#choose) |
| `size.db_max_connections`, `size.db_pool_per_instance` | (since 1.1.6, unset by default) Cloud SQL's connection limit and each instance's pool; a change restarts Cloud SQL | [the database's connections](../google-cloud/operations.md#the-databases-connections) |
| `alert_email`, `drift_check` | who the alerts tell, and the daily check for changes made by hand | [running it](../google-cloud/operations.md#alerts) |
| `admin_members`, `admin_public_ingress` | who may reach the admin service, and from where | [running it](../google-cloud/operations.md#the-admin-ui) |
| `budget_alerts`, `price_check`, `spend_log_days` | budget alerts, the weekly price check against the bill, and old spend records | [running it](../google-cloud/operations.md) |
| `db_replica`, `db_password_round` | a database copy in the second region, and a new database password | [running it](../google-cloud/operations.md#a-database-copy-db_replica) |
| `developer_door` | the second door, for coding tools | [the developers' door](../google-cloud/developers.md) |
| `check_tool_traffic` | the guardrail reads tool calls and answers as they pass | [agents and tools](../google-cloud/agents.md#checking-tool-traffic-on-the-way-check_tool_traffic) |
| `audit_record`, `vpc_sc`, `cmek_keys` | the daily admin record, a data perimeter, your own encryption keys | [governance](../google-cloud/governance.md) |
| `eval_gate` | the eval gate as a mode of the runner job, and the write-once evidence bucket | [running it](../google-cloud/operations.md#the-eval-gate-eval_gate) |
| `dashboard` | the read-only dashboard behind IAP: `members`, `domain`, `memory`, `maximum`, `max_bytes`, `days` (since 1.1.4); `min_instances` (since 1.1.5) | [the dashboard](../dashboard/running.md#on-google-cloud) |
| `agent_issuers` | (since 1.1.6) the catalogue issuers whose agents the gateway accepts; their keys are published hourly by the `<name>-jwks` job | [OIDC agents and the key desk](../google-cloud/oidc.md#agents-by-oidc-without-an-internet-route) |
| `key_desk` | (since 1.1.6) where the key desk runs: `domain` (default `keydesk.<domain>`), `min_instances`, `maximum`; it is on only when the settings put a member on it | [OIDC agents and the key desk](../google-cloud/oidc.md#the-key-desk-behind-the-internal-load-balancer) |
| `own_model_endpoints`, `private_dns_suffixes` | (since 1.1.6) your vLLM servers the gateways may call, at private addresses only | [your own vLLM](../open-edition/own-models.md#on-google-cloud) |

Two gateway environment settings are not Terraform switches: `MODEL_INFO_ON=1` (model facts for evaluators) and
`TASK_IN_SPEND_LOGS=1` (the task id in LiteLLM's spend logs). Both are off by default
([evaluating](../evaluation/index.md#model-facts-and-cost-model_info_on)). Since 1.1.4 a third, `COST_SINK=postgres` with
`COST_SINK_DSN`, also writes each usage record to PostgreSQL
([adapters](../concepts/adapters.md#postgresql-and-files-for-any-machine)).
