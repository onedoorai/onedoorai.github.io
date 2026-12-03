---
title: "The onboarding repository"
description: "An organisation's settings, apart from the gateway's code: which release runs, which models and places are allowed, and one file per team."
---

# The onboarding repository

An organisation's settings live apart from the gateway's code, in a private repository made from the
[onboarding/](https://github.com/fluxorsoft/onedoorai/tree/v1.1.6/onboarding) template: which release runs, which models
and places are allowed, and one file per team. Nothing in it is code.

Keep it **private**: its settings name projects, and its workflow logs show them.

| Path | What it is | Who changes it |
|---|---|---|
| `GATEWAY_VERSION` | The release this organisation runs (also on the `uses:` and `version:` lines of every workflow that calls the gateway's: `deploy.yml`, `evals.yml`, `scorecard.yml`, `model-watch.yml`) | Platform team |
| `settings/evidence/` | Evidence summaries from the eval gate, added by its bot pull requests, never edited (governed evaluation) | The gate |
| `examples/evals/` | An example eval team, suites and catalogue block, read only once copied into `settings/` | Platform team |
| `settings/catalogue.yaml` | Approved models, places, residency rules and limits | Platform team, with security |
| `settings/platform.json` | The platform's choices: address, alerts, admins, size, switches (`variables.tf` in the gateway lists them all) | Platform team |
| `settings/teams/<team>.yaml` | One file per team | Platform team writes it; the team's owner approves |
| `.github/ISSUE_TEMPLATE/team-request.yml` | The request form an app team fills in | Platform team |

## Workflows

| Workflow | When | Does |
|---|---|---|
| `plan.yml` | every pull request | checks the settings against every rule, offline; a broken rule fails it, with every reason |
| `deploy.yml` | merge to main; or by hand (`plan`, `apply`, `settings`, `checks`, `upgrade`, `destroy`) | calls the gateway's own workflow at the pinned release |
| `release-watch.yml` | Mondays, 06:00 UTC | opens an issue when a newer gateway release is out (a pull request with a `RELEASE_WATCH_TOKEN` secret) |
| `rotate.yml` | Mondays, 07:00 UTC | opens a pull request for the next key-rotation step of each team that is due |
| `model-watch.yml` | Mondays, 08:00 UTC | opens an issue for each model within 30 days of its review date, naming the teams that use it; with `replaced_by:`, tests the replacement and comments on the issue |
| `evals.yml` | after each settings deploy | the eval gate for what the change needs; a bot pull request with every outcome. Inert without an `evals:` block |
| `scorecard.yml` | Mondays, 09:00 UTC | the guardrail scorecard for every model whose suites name it. Inert without one |

[Workflows: how they run](workflows.md) has the times, the keyless sign-in and what each deploy action runs.

Governed evaluation (from OneDoorAI 1.1.3) is off until you turn it on: `examples/evals/catalogue-evals.yaml` says
how (an eval team, suites, `schema: 3`, and `eval_gate` in `settings/platform.json`). It needs "Allow GitHub Actions to
create and approve pull requests", and a repository variable `GATE_PACKAGES` for any package your suites' tasks need
(for example `inspect_evals==<version>`). [End to end](../evaluation/end-to-end.md) walks
through a candidate, its approval, a re-test and the scorecard.

## Set up

1. Make this repository from the folder, private. Turn on "Allow GitHub Actions to create and approve pull requests", in the organisation's settings first if it has one.
2. Run the gateway's `clouds/gcp/scripts/bootstrap.sh` with `GITHUB_REPO=<this repository>` and `GITHUB_ENVIRONMENT=gateway`.
3. Create the environment **gateway** here: only `main`, with reviewers, and the variables the bootstrap prints.
4. Protect `main`: pull requests only, `plan.yml` must pass, and a code owner per team file (`.github/CODEOWNERS`).

**On GitHub Free**, private repositories have no environments and no branch protection. Run the bootstrap with
`GITHUB_ENVIRONMENT=""`, set `environment: ""` in `deploy.yml`, and put the variables on the repository: keyless sign-in
then works only from `main`, so **anyone who can write to `main` can deploy**. Keep that list short, or use a paid plan.

**A moved repository.** Run `bootstrap.sh` again with the new `GITHUB_REPO` (or another `GITHUB_ENVIRONMENT`). Since
1.1.4 it replaces the identity provider's condition and says what it trusted and what it trusts now: always exactly one
repository with its environment (or its `main` branch), never wider. The deployer's binding for the old repository
stays, inert (the provider refuses that repository's tokens), and the run prints the command that removes it; with
`REMOVE_OLD_BINDING=1` the same run removes it.

## How a team joins

1. The app team opens an issue from **Request access to the LLM gateway**.
2. The platform team writes `settings/teams/<team>.yaml` from it and opens a pull request.
3. The team's owner approves it; `plan.yml` passes; the platform team merges.
4. `deploy.yml` applies the settings and runs the checks as the team.
5. The team's app reads its key from the secret in its own project and calls the one address.
