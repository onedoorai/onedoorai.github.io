---
title: "The dashboard on AWS"
description: "The read-only OneDoorAI dashboard in the AWS edition: behind oauth2-proxy and your own identity provider, in the private subnets, with one NAT gateway for the sign-in proxy only."
---

# The dashboard on AWS

The same read-only [dashboard](../dashboard/index.md) as on the other editions: the catalogue, eval runs, approvals,
the guardrail scorecard, quality per pound and the adapters. It is off by default; nothing below exists until you turn
it on.

## How people sign in

AWS has no Identity-Aware Proxy, so the AWS edition uses the same sign-in as the open edition: **oauth2-proxy** in
front of the dashboard, with **your own identity provider** over OIDC (Microsoft Entra ID, Okta, Google, Amazon
Cognito, or any other).

![The identity provider's sign-in page, here an Amazon Cognito test pool](../assets/images/aws/dashboard-signin.png)

1. A person opens `https://dashboard.<domain>` from inside your network.
2. The sign-in proxy sends them to your provider, and they sign in there.
3. The proxy lets them through only if their e-mail address is in a domain you allow (`email_domains`). Anyone else
   signs in at the provider and is then refused (403).
4. Everyone signed in sees every page. There are no roles in the dashboard, and it changes nothing.

![The catalogue on AWS: each team's aliases with their Amazon Bedrock models](../assets/images/aws/dashboard-catalogue.png)

## What it makes

Two small tasks, each in its own subnets, so the dashboard itself never gets a way out to the internet:

| Part | Where | What it may do |
|---|---|---|
| **The sign-in proxy** (oauth2-proxy) | new egress subnets, whose only way out is **one NAT gateway** | reach your identity provider; pass signed-in people to the dashboard. No AWS permissions, no database. |
| **The dashboard** | the private subnets, with the door: no route out | answer the sign-in proxy only; read the usage records with a read-only database user, and the eval evidence in S3. No LiteLLM key, no master key, no admin service. |

The door, admin service, runner, database and Redis are unchanged: their subnets still have no route to the internet.
The proxy needs a way out because your provider is on the internet; the browser's own trip to the provider goes through
your normal network, as for any company sign-in.

The dashboard's image has the settings and their Git history baked in at deploy time, so it needs no access to GitHub.

![Eval runs, read from the write-once evidence bucket in S3](../assets/images/aws/dashboard-runs.png)

![The guardrail scorecard on AWS: the eval team's runs (the failures before the judge's own guardrail, the passes after) and the refusals at the door by filter](../assets/images/aws/dashboard-guardrails.png)

## Turn it on

1. At your identity provider, make an OIDC client (a "web app") for the dashboard, with the callback
   `https://dashboard.<domain>/oauth2/callback` and the scopes `openid email profile`. Keep its client ID and secret.
2. In `platform.tfvars`:

    ```hcl
    dashboard = {
      oidc_issuer   = "https://login.microsoftonline.com/<tenant>/v2.0"
      client_id     = "<the client ID>"
      email_domains = ["example.com"]
    }
    ```

3. Deploy with the dashboard's images and the client secret:

    ```bash
    DASHBOARD=on DASHBOARD_CLIENT_SECRET='<the client secret>' \
      SETTINGS_DIR=settings/aws-example PLATFORM_TFVARS=platform.tfvars clouds/aws/scripts/deploy.sh all
    ```

    `deploy.sh` puts the secret straight into Secrets Manager, so it is never in a plan or the Terraform state. Give it
    again only to change it. From GitHub: the variable `DASHBOARD` = `on` and the secret `DASHBOARD_CLIENT_SECRET` in the
    `gateway` environment.

| Setting | Default | |
|---|---|---|
| `oidc_issuer` | (required) | your provider's issuer, `https://...` |
| `client_id` | (required) | the OIDC client's ID |
| `email_domains` | (required) | who may sign in, by e-mail domain. Narrow it further at the provider, by assigning the app to a group. |
| `cpu`, `memory` | 512, 2048 | the dashboard task's size |
| `days` | 90 | how far back usage records are read |

To narrow access to named people, assign the app to them (or a group) at your provider. The proxy accepts only people
the provider lets sign in.

## What it costs

List prices in Europe (Stockholm), checked on 2026-12-16. While it is on, about **US$0.10 an hour** (about US$70 a
month), on top of the platform.

| Item | Price | |
|---|---|---|
| NAT gateway | $0.046 per hour, $0.046 per GB | one, in the first zone; only sign-in traffic goes through it |
| Public IPv4 address (the NAT gateway's) | $0.005 per hour | |
| The dashboard task (0.5 vCPU, 2 GB) | Fargate prices | $0.032/h |
| The sign-in task (0.25 vCPU, 0.5 GB) | Fargate prices | $0.014/h |
| Two secrets (the client's, the cookie's) | $0.40 per secret per month | |

Unlike Cloud Run on Google Cloud, an ECS task runs all the time, so there is no wait for a first page.

![Quality per pound: the gate's score next to the cost per 1,000 samples and the gateway's own record](../assets/images/aws/dashboard-quality.png)

![Adapters on AWS: every adapter Certified for 1.1.8, the AWS ones from the live suite run on AWS](../assets/images/aws/dashboard-adapters.png)

## Tested live on AWS

On 2026-12-16, and again on 2026-12-17 for the screenshots on this page, with a throwaway Amazon Cognito user pool as
the provider:

| Check | Result |
|---|---|
| Nobody signed in | sent to the provider's sign-in page; the dashboard never answers |
| A forged `X-Forwarded-Email` header from outside | ignored: still sent to sign in |
| A person in an allowed domain | signed in; every page answered |
| A person in another domain | signed in at the provider, then refused (403) |
| Straight to the dashboard, around the proxy | no connection (security group) |
| The data | the catalogue from the baked-in settings, eval runs from the S3 evidence, usage from the read-only database user |
| The private subnets | still no route out with the dashboard on |

The test found one bug, in the dashboard itself on every edition: a gate run scored over very few samples has a
"not a number" spread, and the runs API answered 500. It is fixed, with a test: the API now answers such a value as
empty (null).
