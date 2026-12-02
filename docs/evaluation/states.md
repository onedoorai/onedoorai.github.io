---
title: "States and deadlines"
description: "Approved, stale, rejected and pending: what each means, how long a model keeps serving, and when it is withdrawn."
---

# States, stale evidence and the deadline

| State | When | Serves |
|---|---|---|
| `approved` | the newest verdict for the configuration as it is now is passed (or the model needs no evidence) | yes |
| `stale` | it passed before, not for the configuration as it is now (its suites, the judge or its provider model changed) | until its deadline |
| `rejected` | the newest verdict for the configuration as it is now is failed | for its own grace period, if it passed before |
| `pending` | it never passed; a candidate | a candidate: only to the eval team's keys; `status: approved` is refused |

A stale model's deadline is the model's (or team model's) `stale_until: "YYYY-MM-DD"`, else `evals.changed` plus
`evals.stale_days` (14 by default). Write `changed`, to the day, in the pull request that changes a model's suites, the
task or sample files they name (since 1.1.4), the judge or a model's provider model: the onboarding plan compares the pull request with its base and refuses it unless
`evals.changed` is set, or moved to another date, in the same change ("set evals.changed to today's date"). The plan
reads dates from the settings, so it gives the same answer wherever it runs. Every plan warns with each stale model and
its deadline.

A rejected model that passed before (its re-test failed) gets its own grace period, counted from the failed summary's
timestamp: `evals.stale_days`, or its `stale_until` if that date falls after it (an earlier `stale_until` never shortens it). So a
re-test that fails long after the last change still leaves the teams time to move. Every plan warns loudly
(`REJECTED <model>: its re-test failed on <day>; teams on it: ...; serving until <date>`). A model that never passed is
refused as before.

After a deadline the plan still succeeds, and only that model's team models are withdrawn: they leave the deployments,
and the key step takes them off the team, person and agent keys' model lists (and gives them back when they are served
again; only what it took off). A caller is refused by its key, not told the model does not exist. No key is ever left
with an empty model list, which LiteLLM reads as every model: a key whose every model is withdrawn is left as it is
(nothing on it is deployed), and a new key with no model to call is not made. The eval keys leave a withdrawn model out
too, so to re-test a model past its deadline, first move its deadline (`stale_until`) so that it is served again.

The gate picks stale and rejected models up after the change is deployed and tests them again with the retest key; a
passed summary makes them approved again. No team may start using a stale or rejected model (the onboarding plan reads
the pull request's base). The states are in the settings output `evals` (`state`, `deadline`, `served`), and the
withdrawn models in the output `withdrawn`.

**A team model's own suite** (`suite:` on a team model) follows the same states, with one difference: a suite with no
verdict yet on an alias that keeps its model is only a warning (`untested_team_suites`). The alias serves as before; the
change deploys, the gate tests the suite (the diff run picks up every new or changed team suite) and its pull request
adds the summary. A failed suite is rejected and serves for its grace period, also when it never passed (the alias was
serving before its suite was tested); past that it is withdrawn. An alias that **moves to another model** needs a passed
summary for its configuration after the move first: test it with the gate on the new model (`<team>/<alias>:<model>`,
as the retirement re-test does), then move it; the onboarding plan refuses the move otherwise (it compares the pull
request with its base; the deploy's own plan, which has no base, only warns).
