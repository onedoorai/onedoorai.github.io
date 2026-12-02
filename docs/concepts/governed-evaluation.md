---
title: "Governed evaluation"
description: "Models approved for one evaluation configuration, on evidence stored write-once, through reviewed pull requests."
---

# Governed evaluation

A model is approved for **one evaluation configuration**, never for its name, and every run leaves a record. Evaluation
runs through the door itself, with [Inspect](https://inspect.aisi.org.uk/), so its calls are checked, counted and
recorded like any other. All of it is optional (settings schema 3) and off until the settings and the platform turn it
on.

## The parts

| Part | What it is |
|---|---|
| **The eval team** | A team file like any other, with eval keys: candidate, retest, judge and red team. The key step makes them; only the runner reads them |
| **Suites** | Named lists of Inspect tasks with thresholds, in the catalogue. A model names the suites it must pass; a team model may add its own suite |
| **The judge** | The eval team's model that grades. It is never graded itself, and never the model under test |
| **The eval gate** | `onedoorai gate`: runs the suites through the door, checks the thresholds from the `.eval` logs, stores the evidence write-once and writes a summary for every outcome |
| **Evidence** | The `.eval` logs and an evidence file in a write-once store; a summary of each run added to the settings by a bot pull request, never written over |
| **The plan's rules** | Checked on every pull request: no candidate for a team, no judge that grades itself, no suite that only matches strings without a reason, no approval without a passed summary |

## A model's life

1. **Candidate.** The model is added with `status: candidate` and its suites. Only the eval team's candidate and
   red-team keys can call it.
2. **Gate.** The gate runs its suites through the door. The outcome is `passed`, `failed`, `error`, `incomplete` or
   `cancelled`; only `passed` supports approval, and a problem with the run is never a quality failure.
3. **Approval.** A reviewed pull request sets `status: approved` and gives the model to teams. The plan refuses it
   unless the newest verdict for the configuration as it is now is passed. The approver is the reviewer, in Git.
4. **Re-test.** When the configuration changes (the suites, the judge, the provider model or the guardrail), approved
   models become **stale**. They keep serving until a deadline written in the settings, the gate tests them again, and
   a pass makes them approved again. A failed re-test makes a model **rejected**, with its own grace period.
5. **Withdrawal.** Past a deadline, that model's team models leave the deployments and the keys' model lists: a caller
   is refused by its key. No team may start using a stale or rejected model.
6. **Retirement.** A model with `replaced_by` near its review date has its replacement tested on its suites and on each
   affected team's own suite, with the cost per 1,000 samples, old and new.

## The guardrail scorecard

`onedoorai/scorecard`, an Inspect task, measures the guardrail itself: attacks stopped, false refusals, and the filters
that refused. It can be a suite with thresholds, and run every week.

## Read more

- [Evaluating through the door with Inspect](../evaluation/index.md)
- [The eval gate](../evaluation/gate.md) and [states and deadlines](../evaluation/states.md)
- [End to end, from candidate to approval](../evaluation/end-to-end.md)
- [Settings schema 3](../reference/contract.md#8-settings-versions)
