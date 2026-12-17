---
title: "Security and testing on AWS"
description: "Who can reach what in the AWS edition of OneDoorAI, how keys, models, guardrails and records are protected, and what was tested live on AWS."
---

# Security and testing on AWS

## Who can reach what

- **Apps reach the door, nothing else.** The door listens on HTTPS inside your network, for the platform's own network
  and the ranges you list in `app_cidrs`. Apps have no Bedrock permission of their own.
- **The door reaches AWS services, not the internet.** There is no internet gateway and no NAT. Bedrock, Secrets
  Manager, CloudWatch Logs, ECR, STS and S3 are reached through VPC endpoints.
- **Only the door calls models**, with its task role, and that role may call only the catalogue's models in the regions
  you allow (`bedrock_regions`).
- **A team's app reads its own key, the current one.** Its role may read `onedoorai/<team>/llm-gateway-key` with the
  stage `AWSCURRENT` and nothing else. A retired key loses its stage, so even the app that used it cannot read it back,
  and LiteLLM refuses it.
- **The admin service is reached by the runner only**, inside the network. The master key never leaves Secrets Manager
  and the tasks that need it.
- **The dashboard, when on, is reached through its sign-in proxy only.** The proxy runs in its own subnets with one
  NAT gateway, the only way out of the network, and no AWS permissions. The dashboard stays in the private subnets: it
  answers the proxy only, reads usage records as the read-only user and the evidence in S3, and holds no key.
- **The usage records' database has two roles**: the door may only add records, a reader may only read them. Records
  hold counts, names, the cost and the region, never the words.

## Guardrails

The door runs its guards in the order you list (`guardrails`), on questions and on answers, streamed answers included,
and the first refusal wins. A guard that cannot be asked refuses the call: it never lets a call through unchecked.

[Amazon Bedrock Guardrails](https://aws.amazon.com/bedrock/guardrails/) is off by default. Add `bedrock-guardrails` to
`guardrails` and the platform makes a default guardrail and one per team safety rule set, each published (or name your
own with `bedrock_guardrail`; a draft is refused). Then:

- any intervention refuses the call, even where Bedrock would only mask the text, because the door never passes on words
  it did not write;
- the refusal names what acted (`content.violence`, `pii.email`, `topic.<name>`, ...), never the words, and the usage
  record keeps those names;
- Bedrock masks personal data (its "anonymize" action) in answers only. A question holding an email address passes
  when emails are masked; to refuse it in questions too, set that type to block.
- **On requests, Bedrock reads only the caller's words**: the end user's and tools' messages, not your app's own system
  or developer prompt. Bedrock's prompt-attack filter otherwise flags ordinary system prompts ("You answer for Example
  Retail...") as attacks. The open guards still read everything, and answers are read whole. Tested live: a question
  with a system prompt is answered; the same instructions sent as the user's own message are refused.
- **The eval gate's judge** (`<team>_judge` key) has a guardrail of its own without the prompt-attack filter, because
  Inspect sends its grading instructions as the user's message. Every other filter still applies to it, and the
  candidate and scorecard calls stay fully guarded, so the scorecard measures what apps get.

## Records that cannot be changed

The eval gate's evidence and the daily admin record go to S3 buckets with Object Lock in governance mode, for
`evidence_retention_days`. A record is written once: a second write of the same name is refused. Until the retention
ends nobody can delete it, the account's own build role included. A destroy of the platform leaves the buckets whole,
with their guards, and a later deploy takes them back.

## Deploying

- **No stored keys.** The `deploy-aws` workflow signs in with GitHub's OIDC token. Only your repository's `gateway`
  environment (or, where your GitHub plan has no environments, its main branch) may take the deploy role, and the role matches GitHub's newer subjects, which name the owner and
  repository by ID so a renamed or re-created repository cannot take it.
- **The deploy role is fenced**: it may apply the platform, but IAM only on roles and policies named `onedoorai-*`, never
  on itself, and only in your region.
- **The logs mask the account number.** The role's address is kept as a secret.
- **Images are pinned by digest.** A platform that names an image by tag is refused, and LiteLLM's image signature is
  verified before every build.

## Your keys, your perimeter

With `kms_keys`, your own KMS key encrypts the database, Redis, every secret, the record and words buckets and the logs;
with `data_perimeter`, every VPC endpoint and bucket lets only your account through. See
[Governance and people](governance.md).

## Tested live on AWS

Every claim on these pages was run on a real AWS account in Europe (Stockholm), on 16 and 17 December 2026, in four runs,
each torn down after:

| What | Result |
|---|---|
| An app's role reads its key; Nova Micro and Nova Lite answer through the door; a streamed answer | passed (Nova Micro in 0.4 to 1.3 seconds) |
| A card number, another team's model, a wrong key | refused: 400, 403, 401 |
| Usage records | one per call, with the region and the cost, no words |
| Bedrock Guardrails | a violent question refused on the way in, an answer holding an email address refused on the way out, the filters recorded; a system prompt no longer flagged |
| The eval gate, the guardrail scorecard, the retirement re-test | passed through the door; every attack stopped, no false refusals; evidence stored and locked, deleting it refused |
| The admin record | written each day, each linked to the one before |
| Key rotation | both keys worked during the change; the old key refused with 401 after it; the app never read an old key |
| Agents by OIDC, the key desk, the developers' door | 12 of 12 checks |
| Keeping the words | saved for each call, encrypted with the own key, deleted after the team's days, readable by the named reader only |
| A team past its budget | refused, and the 80% alarm reached the e-mail address |
| The door's second stack | failover in about four minutes, back with no failed call |
| The database copy | promoted and returned under load: 971 calls, none failed |
| The upgrade lane | a good image moved the second door first; a broken one stopped the lane with the first door serving |
| Your own KMS key, the perimeter | every store encrypted with the test key; all fourteen endpoints fenced to the account |
| Schedules, drift, the price check | started by EventBridge Scheduler; no drift right after each deploy; the price check read the usage and Cost Explorer |
| The `deploy-aws` workflow | the whole deploy from GitHub with no stored keys; the account number never in the logs; main-branch sign-in without environments |
| The dashboard | sign-in through the provider; another domain refused (403); a forged sign-in header ignored; no way round the proxy ([details](dashboard.md#tested-live-on-aws)) |
| The AWS live suite | `bedrock`, `bedrock-guardrails`, `aws-secrets-manager`, `s3` and `postgres` passed |

The live tests found 28 problems, each fixed before release, with a test where one applies. Terraform tests plan the
platform offline on every change, and the adapters have unit tests against pretend AWS services.

The AWS adapters are **Certified for 1.1.8** on the [adapters page](../concepts/adapters.md), from OneDoorAI's live
suite run on AWS.
