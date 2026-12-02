---
title: "End to end"
description: "From candidate to approval, re-test and scorecard, in an onboarding repository."
---

# End to end: from candidate to approval, re-test and scorecard

In an onboarding repository with `eval_gate` on, the example eval team copied in (`examples/evals/`), and the
repository setting that lets GitHub Actions open pull requests:

1. **The candidate PR.** Add the model with `status: candidate` and its `suites`, and an eval team alias on it. `plan.yml`
   checks every rule; only the eval team's candidate key can call it. Merge.
2. **The gate.** The merge deploys the settings (`deploy.yml`); `evals.yml` then calls the gateway's `gate.yml`, which
   starts the runner job (`MODE=gate`) inside the network. The gate runs the suites through the door, stores the `.eval`
   logs and the evidence in the bucket, and writes a summary for the outcome.
3. **The bot PR.** `gate.yml` copies the run's summaries from the bucket and opens a PR adding
   `settings/evidence/<model>/<timestamp>.json`. Review it (the evidence links are in it) and merge: every outcome is
   kept, passed or not.
4. **The approval PR.** Change `status: candidate` to `status: approved` and give the model to teams. `plan.yml` refuses
   it unless the newest verdict for the configuration as it is now is passed. The approver is the PR's reviewer, in Git.
   With `keys_follow_team: true` in the catalogue (off by default), the deploy's key step adds a **new** alias to the
   team's existing team, person and agent keys, and nothing more is needed. Without it, a team's existing keys keep the
   models they were made with: re-issue that team's keys (`rotate.yml` with `now:`) or widen them through the admin
   service, or its callers are refused the new alias (403). An alias moved to the approved model needs nothing either way.
5. **A change, and the re-test.** A PR that changes a suite or the judge sets `evals.changed` to the day (`plan.yml`
   refuses it otherwise); it plans with a warning naming each stale model and its deadline, and merges. After the
   deploy, `evals.yml` runs the gate on the stale models with the retest key; the bot PR's passed summaries make them
   approved again. A failed one makes the model rejected: it serves for `evals.stale_days` from the failure, and every
   plan names it, the teams on it and the date. Past that, its team models are withdrawn from the deployments and the
   keys.
6. **Retirement.** When a model with `replaced_by` reaches its review window, `model-watch.yml` proposes the replacement
   as a candidate, tests it and each affected team's suite on it, and comments on the model's issue (above).
7. **The scorecard.** Every Monday `scorecard.yml` runs `onedoorai/scorecard` for every model whose suites name it:
   attacks stopped, false refusals, and the filters that refused, in the evidence bucket.
