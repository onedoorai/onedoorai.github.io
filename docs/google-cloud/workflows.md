---
title: "Workflows: how they run"
description: "Every workflow of the onboarding repository and when it runs (plan, deploy, evals, and the Monday jobs at 06:00, 07:00, 08:00 and 09:00 UTC), keyless sign-in with GitHub's OIDC token and workload identity federation in the environment gateway, and what each deploy action runs."
---

# Workflows: how they run

Your settings live in your own repository, made from the
[onboarding/](https://github.com/fluxorsoft/onedoorai/tree/v1.1.7/onboarding) template
([the onboarding repository](onboarding.md)). Changes are pull requests; a merge deploys; Monday jobs keep the release,
the keys, the models and the guardrail scorecard current. The work is done by OneDoorAI's reusable workflows,
`deploy.yml` and `gate.yml`, called at the release pinned in `GATEWAY_VERSION` (for 1.1.7:
`fluxorsoft/onedoorai/.github/workflows/deploy.yml@v1.1.7` with `version: v1.1.7`).

![The onboarding repository's workflows](../assets/images/15-onboarding-workflows.png)

## Every workflow

| Workflow | When | What it does | What it leaves for you |
|---|---|---|---|
| `plan.yml` | every pull request | checks the settings against every rule, offline, with no cloud access; reads the pull request's base too, so no team starts using a stale or rejected model; checks that every workflow calling the gateway's uses the release in `GATEWAY_VERSION` | a failed check with every reason, or "The settings follow every rule." |
| `deploy.yml` | a push to `main` that touches `settings/**` or `GATEWAY_VERSION` (action `settings`); or by hand, with an action (default `plan`) | calls the gateway's `deploy.yml` at the pinned release, in the environment `gateway` ([below](#what-each-deploy-action-runs)) | the run's summary |
| `evals.yml` | after `deploy` completes, only for a successful deploy of a push (a merge); or by hand, with the aliases to test | the eval gate for what the change needs: every candidate, every model or team model whose evaluation configuration changed, every stale model. Inert without an `evals:` block | a bot pull request with a summary for every outcome; approval is a later pull request |
| `release-watch.yml` | Mondays, 06:00 UTC; or by hand | looks for a newer OneDoorAI release tag than the one pinned | an issue with the change to make; with a `RELEASE_WATCH_TOKEN` secret, the pull request itself |
| `rotate.yml` | Mondays, 07:00 UTC; or by hand, with `now` for a key that leaked | `onedoorai rotate`: the next key-rotation step for each team that is due; checks the rotated settings against every rule itself | one pull request; the deploy that follows applies it (`ROTATE_TOKEN` where Actions cannot open pull requests) |
| `model-watch.yml` | Mondays, 08:00 UTC; or by hand | an issue for each catalogue model within 30 days of its `review_by` date, naming its teams; with `replaced_by:` and an `evals:` block, makes the replacement testable and runs the gate on it with each affected team's suite | issues, bot pull requests, and a comment on the model's issue with each status, the cost per 1,000 samples (old and new) and the evidence |
| `scorecard.yml` | Mondays, 09:00 UTC; or by hand | the guardrail scorecard (`onedoorai/scorecard`) through the door with the eval team's keys, for every model whose suites name it. Inert without one | evidence in the bucket; the job fails when a threshold is missed. It approves nothing, so no pull request |

The bot pull requests need "Allow GitHub Actions to create and approve pull requests". Pull requests opened with the
workflow's own token start no other workflow, which is why `rotate.yml` and `model-watch.yml` check the settings'
rules themselves. GitHub's own token may not change files under `.github/workflows/`, so `release-watch.yml` opens an
issue unless it has a token of its own.

The open edition has no deploy workflow: the same settings repository and the same plan rules, and you apply on the
machine yourself (`terraform apply` in `clouds/vm`, then the runner's key step).

## Keyless sign-in

The deploy and the gate sign in to Google Cloud without a stored key. GitHub gives the job an OIDC token
(`id-token: write`), and workload identity federation exchanges it for a short-lived token of the deployer service
account (`google-github-actions/auth`, with the repository variables `GCP_PROVIDER` and `GCP_IDENTITY` that the
bootstrap prints). The bootstrap makes the identity provider accept only one repository's environment `gateway`:
protect that environment with reviewers, and they approve every deploy. On GitHub Free, private repositories have no
environments; then sign-in works only from `main` ([set up](onboarding.md#set-up)).

## What each deploy action runs

![deploy.yml: what each action runs](../assets/images/16-deploy-actions.png)

One deploy at a time (the concurrency group `gateway`, never cancelled midway), 75 minutes at most. Your settings are
checked out into `org/`, and the release's code at its tag.

| Action | Images | Step 1 plan | Step 1 apply | Step 2 settings | Restart apps | Example apps | Checks | Cost reports | Upgrade lane | Destroy |
|---|---|---|---|---|---|---|---|---|---|---|
| `plan` | yes | yes | | | | | | | | |
| `apply` | yes | yes | yes | yes | yes | yes | yes | yes | | |
| `settings` (a merge) | runner (and dashboard) | yes | yes | yes | yes | | | | | |
| `checks` | | | | | | | yes | yes | | |
| `upgrade` | yes | | | | | | in the lane | | yes | |
| `destroy` | | | | | | | | | | yes |

- **Images.** LiteLLM's image signature is verified with cosign before anything is built; then the gateway, runner, app
  (and dashboard, when it is on) images are built and pushed to Artifact Registry, and listed by digest in the
  summary. `settings` rebuilds only the runner (and the dashboard, which shows the settings): the gateways and apps keep
  their images.
- **Step 1, Terraform** (`clouds/gcp/platform`): the plan, shown in the summary; then the apply. State is in its bucket.
- **Step 2, the LiteLLM settings**: the runner job `<name>-config` with `MODE=apply`, inside the network: teams, keys
  (the key step), the agents' map and budgets, through the admin service.
- **Restart the apps**: the services a team file lists under `restart:`, for the teams whose `keys:` line changed in the
  push (only when called from an onboarding repository).
- **The example apps**: `apply` only.
- **Checks, as each team**: each team's `<team>-check` job in its own project and region; a failure fails the run. A team
  with no example app (an eval team) has no check job, and is skipped.
- **Cost reports**: the views over the usage dataset, unless the variable `USAGE_BIGQUERY` is `false`. A view whose
  columns do not exist yet is a warning, not a failure.
- **Destroy**: the runner job with `MODE=destroy`, then Terraform destroys the apps and the platform. It leaves, by
  design, the evidence bucket until its retention ends, the state bucket, and subnets Cloud Run still holds for a while.

### The upgrade lane

`upgrade` is for a new LiteLLM version or release, and needs two gateway regions:

1. **One region first**: the new images go to the migration, the admin service and one region (the `canary_region`);
   the other regions keep the gateway they had. Then the key probe (`MODE=probe`), the settings (`MODE=apply`), and the
   checks of the teams served in that region.
2. **Then every region**, and every team's checks.

A failure in the first part stops the run before the other regions move: traffic stays on the last good revision there
([upgrading LiteLLM](operations.md#upgrading-litellm-the-lane)).

Measured for 1.1.6: an `apply` from the onboarding repository took 21 minutes, a `destroy` 12 minutes; a 1.1.5
deployment upgraded to 1.1.6 with the same settings planned the images only (0 to add, 5 to change, 0 to destroy).
