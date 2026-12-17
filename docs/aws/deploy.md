---
title: "Deploy on AWS"
description: "Deploy the AWS edition of OneDoorAI: bootstrap the account, write the settings, run one script or the GitHub workflow, give apps their address and key, and tear it down."
---

# Deploy on AWS

You need an AWS account with Amazon Bedrock enabled for the models you want, Docker, Terraform 1.11 or later, and the
AWS CLI signed in with a role that may create the platform (for example `PowerUserAccess` plus IAM on roles and
policies named `onedoorai-*`). Everything below runs from the root of the
[onedoorai repository](https://github.com/fluxorsoft/onedoorai).

!!! note "A new AWS account"
    Bedrock answers only on a paid plan: on the free plan its token quotas are zero. Upgrading keeps your credits, and
    they are used first.

## 1. Bootstrap, once per account

```bash
clouds/aws/scripts/bootstrap.sh
```

It makes the bucket that holds Terraform's state and the image repositories (`onedoorai/door`, `onedoorai/runner`, and the
dashboard's, sign-in's and log router's).

## 2. Settings

A settings folder, as on the other editions: a model catalogue and one file per team. Start from
`settings/aws-example`. A team on AWS says `cloud: aws` and uses Bedrock models:

```yaml
cloud: aws
owner: support-leads@example.com
residency: eu
models:
  chat: {model: eu.amazon.nova-micro-v1:0, locations: [eu-north-1]}
  careful: {model: eu.amazon.nova-lite-v1:0, locations: [eu-north-1]}
budget_monthly_usd: 5
limits: {rpm: 60, tpm: 100000}
keys: [1]
key_days: 30
```

A Bedrock model is served only to a team with `cloud: aws`; the plan refuses anything else and says why.
`settings/aws-evals-example` adds the eval gate: a candidate model, a judge and a suite.

The platform's own switches go in a `platform.tfvars` file, for example:

| Setting | Default | What it does |
|---|---|---|
| `door_count` | 2 | door copies, spread over two zones |
| `guardrails` | `rules,presidio` | the door's guards, in order; add `bedrock-guardrails` and the platform makes the Bedrock guardrails (or names yours with `bedrock_guardrail = { id, version }`) |
| `bedrock_regions` | EU regions | where model calls may run |
| `eval_gate` | false | the eval gate and its write-once evidence bucket |
| `audit_record` | true | the daily admin record in a write-once bucket |
| `evidence_retention_days` | 365 | how long records are locked; use 1 on a test platform |
| `app_cidrs` | none | address ranges, besides the platform's own network, allowed to call the door |
| `alarm_email` | none | where CloudWatch alarms are sent |
| `db_multi_az` | false | a standby database in the other zone |
| `github_repository` | none | the repository whose `gateway` environment may deploy (see below) |
| `github_environment` | `gateway` | `""` where your GitHub plan has no environments: the main branch only |
| `dashboard` | off | the read-only dashboard behind your identity provider ([the dashboard on AWS](dashboard.md)) |
| `second_region` | none | a second stack with DNS failover and the upgrade lane ([Running it](operations.md)) |
| `kms_keys`, `data_perimeter` | none, false | your own KMS keys; the endpoints and buckets fenced to your account ([Governance](governance.md)) |
| `agent_issuers`, `developer_door` | none | agents by OIDC; the developers' door ([Governance](governance.md)) |
| `price_check`, `price_check_above` | false | the weekly price check against Cost Explorer |

Every setting, with its default and checks, is in
[clouds/aws/platform/variables.tf](https://github.com/fluxorsoft/onedoorai/blob/v1.1.8/clouds/aws/platform/variables.tf).
| `deletion_protection` | true | set false before tearing down |

## 3. Deploy

```bash
SETTINGS_DIR=settings/aws-example PLATFORM_TFVARS=platform.tfvars clouds/aws/scripts/deploy.sh all
```

In order, and it stops at the first step that fails:

1. builds the door and runner images and pushes them to your repositories, pinned by digest;
2. applies the platform (`clouds/aws/platform`);
3. runs LiteLLM's database migration;
4. makes the usage records' database and its writer and reader (`MODE=dbinit`);
5. applies the settings and makes the keys (`MODE=apply`);
6. rolls the door and waits until it is healthy.

Before step 1 it verifies LiteLLM's image signature (cosign, BerriAI's release workflow) and refuses an unsigned
image. With the dashboard on, add `DASHBOARD=on` (and `DASHBOARD_CLIENT_SECRET` the first time): step 1 also builds the
dashboard and copies the sign-in proxy's image, and step 2 puts the client secret in Secrets Manager. When a team keeps
its words, add `CAPTURE=on`, which builds the log router.
`deploy.sh images`, `platform`, `tasks` and `destroy` run one part. A first deploy takes about 20 minutes, most of it
the database and Redis.

## 4. Give apps the door

Each team gets an IAM role for its app (`onedoorai-<team>-app`, or a role you name with `app_role`). That role may read
the team's key from `onedoorai/<team>/llm-gateway-key`, the current value only. The app needs:

- the address, `https://door.<domain>/v1` (the domain defaults to `onedoorai.internal`);
- the door's certificate authority, from the platform's output `door_ca_pem` (or bring your own certificate with
  `certificate_arn`);
- its key, read at start with its role.

```python
import boto3
from openai import OpenAI

key = boto3.client("secretsmanager").get_secret_value(
    SecretId="onedoorai/support/llm-gateway-key", VersionStage="AWSCURRENT")["SecretString"]
client = OpenAI(base_url="https://door.onedoorai.internal/v1", api_key=key)
print(client.chat.completions.create(model="support-chat",
      messages=[{"role": "user", "content": "Hello"}]).choices[0].message.content)
```

Point the app's TLS at the door's certificate authority (for example `SSL_CERT_FILE` or `REQUESTS_CA_BUNDLE`).

**Rotating a key** works as on the other editions: `keys: [1, 2]`, deploy, restart the app (it now reads key 2), then
`keys: [2]`. Both keys work in between; the old one is refused with 401 at the end.

## Deploying from GitHub (no stored keys)

1. Once per account, an administrator makes GitHub's OIDC provider:

    ```bash
    aws iam create-open-id-connect-provider --url https://token.actions.githubusercontent.com \
      --client-id-list sts.amazonaws.com
    ```

2. Set `github_repository = "<owner>/<repository>"` and run `deploy.sh platform` once from a laptop. It makes the role
   `onedoorai-deploy`, which only that repository's `gateway` environment may take. If
   `gh api repos/<owner>/<repository>/actions/oidc/customization/sub` shows `"use_immutable_subject": true` (newer
   repositories), also set `github_subject_prefix` to its `sub_claim_prefix`.
3. In the repository, make an environment named `gateway` with required reviewers and only the branches that deploy.
   Give it the secret `AWS_DEPLOY_ROLE` (the output `deploy_role`) and the variables `SETTINGS_DIR`, `PLATFORM_TFVARS`
   and `AWS_REGION`; for the dashboard, the variable `DASHBOARD` (`on`) and the secret `DASHBOARD_CLIENT_SECRET`.
   Where your GitHub plan has no environments (private repositories on GitHub Free), set `github_environment = ""`:
   the role then accepts only the repository's main branch, as on Google Cloud. Put the secret and the variables on
   the repository itself.
4. Run the `deploy-aws` workflow. It does the same steps as `deploy.sh all`. The logs mask the account number.

From your onboarding repository, set the repository variable `ONEDOORAI_CLOUD` to `aws`: its `deploy.yml` then calls
`deploy-aws` for every merged settings change, and the eval gate workflows run with `cloud: aws`. The template's
[examples/aws](https://github.com/fluxorsoft/onedoorai/tree/v1.1.8/onboarding/examples/aws) has the settings to start
from.

The deploy role may apply the whole platform, as the Google Cloud edition's deployer does. Whoever can run the
`gateway` environment can change the platform, so protect it with reviewers.

## Tear down

Set `deletion_protection = false`, deploy the platform once, then:

```bash
clouds/aws/scripts/deploy.sh destroy
```

Tear down from a laptop, not from the workflow: a destroy run by the deploy role would delete that role partway
through. The destroy also deletes the secrets the door made while it ran, and running it again is safe. Then check that
nothing named `onedoorai` is left (cluster, load balancer, database, Redis, endpoints, secrets).

**Two buckets stay**: the evidence and the admin record (`onedoorai-evidence-<account>`, `onedoorai-audit-<account>`).
Their objects are locked for `evidence_retention_days`, so nobody can delete them earlier, you included. The destroy
leaves them whole, with their policy and public access block, and a later deploy takes them back. Write down the date
the retention ends, then delete every object version and the bucket (the commands are in
[clouds/aws/README.md](https://github.com/fluxorsoft/onedoorai/blob/v1.1.8/clouds/aws/README.md#tear-down)). The state
bucket and the image repositories go by hand when you are done with the account.
