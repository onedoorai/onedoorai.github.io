---
title: "The eval gate"
description: "onedoorai gate: a model's suites through the door, thresholds, write-once evidence and a summary for every outcome."
---

# The eval gate: `onedoorai gate`

Since 1.1.3, off unless the settings have an `evals:` block (schema 3) and the platform turns the runner's gate mode on
(`eval_gate`, [operations](../google-cloud/operations.md#the-eval-gate-eval_gate)). Model evaluation is an auditable lifecycle: a model
is approved for one evaluation configuration, never for its name, and every run leaves a record.

```bash
pip install "onedoorai[inspect]"      # installed, never from a source checkout: Inspect names the plug-in's hook after the package
onedoorai gate --settings settings --base origin/main --list          # what this change must be tested for: no keys, no door
EVAL_KEY_CANDIDATE=... EVAL_KEY_RETEST=... EVAL_KEY_JUDGE=... \
  onedoorai gate --settings settings --aliases candidates --door https://llm.internal.example.com/v1 --bucket your-evidence-bucket
```

- **What it tests.** `--aliases`: catalogue models, `<team>/<alias>`, `<team>/<alias>:<model>` (a team's suite on
  another catalogue model, as after a move), `candidates` (the default), `stale` (every stale or rejected approved model)
  or `all`; any name may end in `#<trigger>`. `--base <git ref>`: every candidate, every model whose configuration
  changed, every team model with its own suite that is new or changed, and every stale or rejected model. `--tasks`:
  only these tasks (the scorecard); such a run approves nothing, so it writes evidence but no summary.
- **Keys.** Each subject runs through the eval team's alias on the same catalogue model: a candidate with the candidate
  key, every other model with the retest key; the judge (`evals.judge`, the grader role) with the judge key. The keys'
  model lists in LiteLLM keep them apart. `--keys env` reads `EVAL_KEY_CANDIDATE`, `EVAL_KEY_RETEST` and
  `EVAL_KEY_JUDGE`; `--keys secret-manager` reads the secrets `llm-eval-key-<role>` the run needs, in the eval team's
  project, with the runner's own identity (the only one allowed). Never printed, never in the evidence: the evidence names
  the keys (`evals_retest`), never their values. A subject with no eval alias its key may call is recorded as an error,
  with the reason.
- **Thresholds.** `{name: minimum}`; `<name>_max: value` is a maximum. A name is a scorer (its `accuracy` metric, else
  its `mean`, else its first metric), or a metric of exactly one scorer (the scorecard's `attacks_stopped`). Scores are
  read back from the `.eval` files (`read_eval_log`): the evidence is the file an auditor opens in Inspect View.
- **Tasks.** A path in the settings folder (`suites/faq.py`), a registry name (`inspect_evals/arc_easy`, of a package
  installed beside the gate: `GATE_PACKAGES`), or `onedoorai/scorecard`. Task arguments (`args:`) that are files in the
  settings folder are given by their full path. Task and sample files are part of the configuration.
- **Fail closed.** `INSPECT_REQUIRED_HOOKS=onedoorai/onedoorai_correlation` is set, and the first sample's model calls
  must carry their own `X-Task-Id` in the log. The judge is checked at run time too: a different alias and a different
  catalogue model from the one graded. Without `--door-model-info` (the door's `MODEL_INFO_ON`), the catalogue's prices
  are given to Inspect, so the evidence carries cost.

| Status | Exit | Meaning |
|---|---|---|
| `passed` | 0 | every threshold met |
| `failed` | 1 | a score below a threshold (`failure_category: quality_threshold`) |
| `error` | 2 | the run broke, a named scorer is missing, tagging was off, the judge check failed, a key could not be read, or the settings cannot test the subject |
| `incomplete` | 2 | the run finished with samples missing |
| `cancelled` | 2 | the run was cancelled |

A door that answers `503 guardrail_unavailable` (its guardrail cannot be asked) is not retried by the gate: the run is
an `error` at once, its `why` naming the unavailable guardrail, whatever the scores. An outage is never a verdict. A
subject past its deadline is not run: its `error` says `withdrawn: deadline YYYY-MM-DD passed` (move its
`stale_until`, or `evals.changed`, forward to re-test it).

Only `passed` supports approval, and a problem with the run is never recorded as a quality failure. Every outcome is
recorded: an evidence JSON and a summary, committed through the bot PR. When the evidence cannot be stored, the exit is
2, the job's log line (`llm eval gate`, `evidence_stored: false`) carries the summary, and an alert fires.

**The evidence** (`gs://<bucket>/evidence/<subject>/<run id>/`): the `.eval` logs, `evidence.json`, and
`summary/<path in the settings>`. `evidence.json` (format 1) holds `uri`, `subject`, `alias`, `model`, `provider_model`,
`door`, `settings_digest`, `suite_digest`, `commit`, `gateway_version`, `litellm_version` (the version the door runs, which the door's filter names in an
`X-LiteLLM-Version` header; else the runner's `LITELLM_VERSION`; else null), `inspect_version`,
`guardrail` (`{adapter, rule_set}`), `judge` (`{alias, model}`), `keys` (names only), `evaluation_type`, `trigger`,
`run_id`, `previous_summary`, `when`, `status`, `failure_category`, `why`, `tasks` (a part of the suites, or null),
`cost_usd` and `tokens` (`{candidate, judge}`), and `runs` (`[{suite, task, eval_id, log, log_sha256, status, samples,
checks}]`). Each `.eval` log also carries the provenance in Inspect's own eval metadata (key `onedoorai`) and tags. The
summary is copied from it ([the contract](../reference/contract.md#8-settings-versions)); nothing in it is typed by hand.

**The bot PR.** `onedoorai gate pr --from <the run's summary folders> --run-id <id>` adds the summaries (it refuses to
write over one) on `evals/<run id>` as the workflow's bot and opens the PR with the GitHub CLI and the workflow's own
token.
