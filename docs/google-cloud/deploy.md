---
title: "Deploy"
description: "The bootstrap, the deploy workflow and its actions, adding a team, calling the door, and who may do what."
---

# Deploy

You need a gateway project, one project per team, and an owner of all of them for the bootstrap. The steps below deploy
from a copy of the repository; for an organisation, the same workflow runs from an
[onboarding repository](onboarding.md) at a pinned release.

!!! warning "The defaults build a trial"
    One database in one zone, Redis without a replica, a private certificate authority whose key is in the Terraform
    state, no alerts. Set the production sizes and your own certificates before real traffic:
    [choose](index.md#choose).

## 1. The bootstrap

Once: the APIs, the state bucket, the image repository, and a keyless identity for GitHub Actions.

```bash
PROJECT=my-gateway TEAM_PROJECTS="orders-project support-project" GITHUB_REPO=owner/repo \
  REGION=europe-west2 clouds/gcp/scripts/bootstrap.sh
```

It is safe to run again with the same settings. Since 1.1.4 it also enables Identity-Aware Proxy and makes its service
agent, for the [dashboard](../dashboard/running.md#on-google-cloud); run with another `GITHUB_REPO`, the identity
provider trusts only the new repository ([a moved repository](onboarding.md#set-up)).

## 2. The GitHub environment

In GitHub, create the environment **`gateway`**: allow only the `main` branch, add reviewers, and set these variables
(the bootstrap prints the first three):

| Variable | Example |
|---|---|
| `GCP_PROJECT`, `GCP_IDENTITY`, `GCP_PROVIDER` | printed by the bootstrap |
| `GCP_REGION` | `europe-west2` |
| `SETTINGS_DIR` | `settings/mycompany` (default `settings/example`) |
| `PLATFORM_TFVARS` | JSON of [clouds/gcp/platform/variables.tf](https://github.com/fluxorsoft/onedoorai/blob/v1.1.6/clouds/gcp/platform/variables.tf): `{"domain": "llm.example.internal", "alert_email": "llm-team@example.com", "admin_members": ["group:llm-admins@example.com"]}` |
| `APP_MEMBERS` | JSON: who may open the example apps |
| `EXAMPLE_PROJECTS` | only with the example settings: `{"orders-project-id": "...", "support-project-id": "..."}` |

## 3. The deploy workflow

| Action | Does |
|---|---|
| `plan` | verifies and builds the images, shows what step 1 would change |
| `apply` | step 1 (Google Cloud), step 2 (LiteLLM's settings), the example apps, then the checks |
| `settings` | a settings change only: the gateways and apps are not redeployed |
| `checks` | runs the checks again, as each team |
| `upgrade` | a new LiteLLM in one region first, then everywhere ([the upgrade lane](operations.md#upgrading-litellm-the-lane)) |
| `destroy` | removes everything |

The first apply takes about 20 minutes, most of it Cloud SQL. `destroy` ends with an error about subnets: Cloud Run
keeps their addresses for an hour or two. Everything that costs money is gone by then; run `destroy` again once they are
released.

!!! warning "Keep the repository you deploy from private"
    Workflow logs show project ids.

**Two steps, two states.** Step 1 (`clouds/gcp/platform`) is Google Cloud, applied by GitHub. Step 2
(`gateways/litellm/config`) is LiteLLM's models, teams and keys, through
[LiteLLM's Terraform provider](https://github.com/BerriAI/terraform-provider-litellm). It is applied by the **runner**, a
Cloud Run job inside the network, so the admin service is never public and GitHub never holds the master key.

![Configure](../assets/images/3-configure.png)

## Add a team

Add `settings/<yours>/teams/<team>.yaml` and open a pull request (the whole file is in
[rules as files](../concepts/rules-as-files.md#a-team-file)). When the plan passes, run `bootstrap.sh` for the new
project and the `settings` action. To remove a team, delete its file: its grant, key, secret and network go.

## Call it from an app

```bash
curl https://llm.internal.example.com/v1/chat/completions \
  -H "Authorization: Bearer $LLM_KEY" -H "Content-Type: application/json" \
  -d '{"model": "support-chat", "messages": [{"role": "user", "content": "Hello"}]}'
```

The app reads its key from the secret in its own project. The two example apps
([apps/app.py](https://github.com/fluxorsoft/onedoorai/blob/v1.1.6/apps/app.py)) run in two different projects:

| Order reader (team orders) | Support chat (team support) |
|---|---|
| ![Order reader](../assets/images/ui-app-orders.png) | ![A blocked prompt](../assets/images/ui-app-blocked.png) |

## Who may do what

| Identity | In the gateway project | In a team's project |
|---|---|---|
| Gateway (`<name>-gateway`), also the developers' door | read its secrets, call Model Armor | **predict only** (`aiplatform.endpoints.predict`), through a custom role |
| Admin service (`<name>-admin`) | read its secrets | nothing: it cannot call a model |
| Runner (`<name>-runner`) | read the master key, call the admin service, its own state bucket; write the agents' map and the admin record; read usage and billing (price check) | write the team's key, and each person's, to their own secrets; disable a removed key's values |
| Scheduler identities (`-scheduler`, `-budgets`, `-pricecheck`, `-audit`) | start the runner with one mode | nothing |
| The team's app (`llm-app`) | nothing | read the team's one secret. **No model access** |
| A member | nothing | read their own `llm-key-<handle>` |
| An agent's identity | nothing: its Google ID token is accepted by the gateway | nothing |
| People in `admin_members` | open the admin service (Cloud Run IAM), then log in to LiteLLM | nothing |
| GitHub Actions (`<name>-github`) | deploy, from one repository (and its `gateway` environment where the plan has environments) | deploy the rows above; with `VPC_SC_POLICY`, edit perimeters in that policy |

An app that calls the model API directly with its own identity gets a 403. A team's key cannot name another team's
model. Two teams' networks are each peered to the gateway's, and not to each other.

![Every secret and identity](../assets/images/6-secrets.png)

## Upgrading from 1.0.0

1. Read the release notes. Move the deploy into an onboarding repository, or keep it where it is.
2. Run `plan`: only the images change, and the 1.0.0 keys and their secret versions show as "will no longer be
   managed".
3. Run `apply`. The settings step forgets the keys (`removed`, never destroyed) and the key step adopts them by name.
4. Run `checks`. Then switch on what you want, one switch at a time. Run the bootstrap again first (it is safe to
   repeat): 1.1.0's switches need a few more roles for the deployer (keeping words: BigQuery in the team projects).
5. When ready, set `key_maker: litellm` in the catalogue: nothing is revoked.
