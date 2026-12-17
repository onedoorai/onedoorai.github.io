---
title: "Releases"
description: "What OneDoorAI 1.1.1, 1.1.2, 1.1.3, 1.1.4, 1.1.5, 1.1.6, 1.1.7 and 1.1.8 changed."
---

# Releases

Each release is a tag of [fluxorsoft/onedoorai](https://github.com/fluxorsoft/onedoorai/releases), the
[onedoorai](https://pypi.org/project/onedoorai/) package at the same version, and signed images at
`ghcr.io/fluxorsoft/onedoorai/{gateway,runner,app,dashboard}` (dashboard since 1.1.4) and, since 1.1.5,
`ghcr.io/fluxorsoft/onedoorai/{door,door-classifier,door-gpu,runner-open}`. Since 1.1.6 each image carries a signed SBOM.
Additions are off by default: a deployment upgraded with the same
settings behaves as before, except for the fixes.

## 1.1.8

December 2026 (tested live on AWS on 16 and 17 December 2026).
[Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.8). `pip install onedoorai==1.1.8`.
The AWS edition. Additions only: a Google Cloud or open edition deployment upgraded with the same settings behaves as
before. LiteLLM stays at 1.110.3.

**New**

- **[The AWS edition](aws/index.md)**, feature for feature with the Google Cloud edition: the door on ECS Fargate
  behind an internal HTTPS load balancer with no internet route, Amazon Bedrock, Bedrock Guardrails, Secrets Manager,
  RDS PostgreSQL, ElastiCache Redis, S3 with Object Lock, EventBridge Scheduler jobs and CloudWatch alarms; agents by
  OIDC, the key desk, the developers' door, keeping the words, cost report views, per-team safety rules, your own KMS
  keys, a data perimeter, the dashboard behind your own identity provider, a second region with DNS failover, a
  database copy and the upgrade lane. Delivered by the `deploy-aws` workflow with no stored keys.
- **Three AWS adapters**: `bedrock`, `bedrock-guardrails` and `aws-secrets-manager`, Certified for 1.1.8.
- **Levels carry forward.** An adapter whose code has not changed since its last live pass stays Certified; a changed
  one needs a new live pass ([levels](concepts/adapters.md#the-levels-in-118)). Every adapter is Certified for 1.1.8
  except `secret-manager`.
- **Onboarding on AWS**: the template's `deploy.yml` calls `deploy-aws` when the repository variable `ONEDOORAI_CLOUD`
  is `aws`, and the eval gate workflows run with `cloud: aws`. A repository on a GitHub plan without environments signs
  in from its main branch only.

**Fixes on every edition**

- The dashboard's runs API answered 500 for a gate run with a "not a number" score; such values are now empty.
- An agent whose key existed but was missing from a lost agents' map was locked out; it now gets a new key.
- Secrets the key step makes use your own encryption key when one is set.

**Know these**

- Failover on AWS takes about four minutes, against seconds on Google Cloud
  ([why](aws/operations.md#why-about-four-minutes)).
- The second region was tested in one region (the test account allowed one): failover, the database copy and the
  upgrade lane were proven; the delay between regions and copying to another region were not.
- LiteLLM 1.112.1 is still not in OneDoorAI: its throughput regression
  ([BerriAI/litellm#56532](https://github.com/BerriAI/litellm/issues/56532)) has no released fix yet.

## 1.1.7

December 2026 (tested live on 4 December 2026). [Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.7).
`pip install onedoorai==1.1.7`. Fixes only, found by running the open edition end to end: nothing new to switch on, and
nothing that was on changes. LiteLLM stays at 1.110.3; the runner and dashboard images move to Inspect 0.3.294 (the
Inspect plug-in is tested with 0.3.292, 0.3.293 and 0.3.294). Eleven open edition adapters are Certified for 1.1.7 by a
live run; the Google Cloud adapters stay Tested (1.1.6) ([levels](concepts/adapters.md#the-levels-in-117)).

**Fixes**

- **The admin record works beside the key desk.** On the open edition the key desk writes its events to the same store
  as the daily admin record (`audit/keydesk-<time>-<id>/`). `onedoorai audit` took the newest folder as the previous
  record, so from the first key desk sign-in on, every run failed (HTTP 404). It now reads only admin-record folders
  (`audit/<UTC time>/`), and the chain continues; the Google Cloud reader takes only `audit/<time>.json` as well.
- **A generated file never becomes a directory.** The doors mount the files in `generated/` with
  `create_host_path: false`: a file missing for a moment (an apply while a door restarts) now stops that container
  ("bind source path does not exist"), and the next start after the apply works. Before, Docker left an empty
  root-owned directory in its place and the apply failed. The safe order: stop the doors, apply, start them
  ([get started](open-edition/getting-started.md#teams-and-keys)).
- **A team without `cloud: vm` is told so.** A team file that names no cloud and lacks only `project` and
  `app_service_account` gets "(a team on the open edition's machine says cloud: vm and needs neither)".
- **The dashboard works with today's libraries.** `opentelemetry-api` 1.46.0 breaks the telemetry of FastAPI 0.165, so
  every dashboard request answered 500 on a fresh install. The dashboard image pins 1.45.3, and the `[dashboard]` extra
  requires `opentelemetry-api<1.46`.
- **Adapter levels follow the release being checked.** `scripts/levels.py check` without `--release` now checks for the
  package's own version, as the publish step does, so the two can no longer disagree.
- **Documentation** ([install anywhere](open-edition/install.md), [notes for evaluators](evaluation/notes.md)): make
  `/opt/onedoorai` yours before cloning as an ordinary user; the door starts only when every key the catalogue names is
  stored; `keys_follow_team` (or a rotation) when a team gains a model or a fallback; switching doors (stop and remove
  the running one first: both use 4001); while PostgreSQL is down, calls are answered but their records are not written
  or retried; a judge on a CPU (`--max-connections 1`, short judge instructions); the open example catalogue names its
  `model_provider` (`ollama`) and `identity` (`oidc`).

**Upgrading from 1.1.6** (measured live on 4 December 2026, a door with 1.1.6 data): back up, stop the doors, apply
`clouds/vm`, start them, run the key step. About a minute; every key and usage record kept; no database migration
(LiteLLM is unchanged).

**Tested live**, 4 December 2026, the open edition on one VM: the route of a new install on 1.1.6, the upgrade in place,
then `live/run.py`. OIDC 13 of 13 against Keycloak 26.4.7; postgres, the files evidence store, the files key store,
Ollama, the Gemini API, rules, Presidio, the classifier, S3 (SeaweedFS and Cloudflare R2) and vLLM (vllm-openai-cpu
0.34.0) all passed ([what was tested](open-edition/running.md#what-was-tested)). The Google Cloud adapters (`vertex`,
`model-armor`, `google`, `bigquery`, `gcs`) were not live-tested for 1.1.7 and stay Tested (1.1.6); `secret-manager`
stays Community.

**The tag 1.1.8-rc1** holds the same fixes on LiteLLM 1.112.1. It is source only (no images, no package) and is not a
release: with one worker per door it answered about 13% fewer calls a second than 1.110.3 at the door's limit, and
upstream LiteLLM alone showed the same direction (median 1.68 s instead of 1.01 s at 60 calls a second against a 1 s
model). LiteLLM 1.110.3 stays until that is understood.

## 1.1.6

December 2026 (tested live on 3 December 2026). [Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.6).
`pip install onedoorai==1.1.6`. LiteLLM stays at 1.110.3; Inspect at 0.3.292. Additions are off unless chosen: a 1.1.5
deployment on Google Cloud upgraded with the same settings behaves as before, and its plan changes the images only
(measured live: 0 to add, 5 to change, 0 to destroy). Fifteen adapters are Certified for 1.1.6 by a live run
([levels](concepts/adapters.md#the-levels-in-116)). Since this release, agents sign in with their own OIDC identity,
and people get their own key from the key desk by signing in.

**Additions**

- **Agents sign in with their own OIDC identity**, on any edition ([identity](concepts/identity.md)). The catalogue
  allow-lists an issuer (`identity_issuers`, with its `door_audience`); a team file names an agent by
  `{issuer, subject}` and the models it may use. Nothing is inferred: no email matching, no team key, no fallback.
  Every call: `iss` exactly an allow-listed issuer; `alg` allowed (never `none` or `HS*`) and the signature; `aud`
  contains the door's audience; at most one hour of life; `exp` and `nbf` within the leeway (60 s); `(issuer, sub)` an
  agent and not stopped. Any failure is a 401. With no keys at all the call is a 503 `identity_unavailable`, never a
  pass. `onedoorai agents stop` blocks the agent's key in every door within 30 s. New identity adapter `oidc`:
  Keycloak Certified (`against keycloak-26.4.7`); Entra ID, Okta and Auth0 Community.
- **On Google Cloud, still without an internet route** (`agent_issuers`): a job of its own, `<name>-jwks`, with no VPC,
  fetches only the allow-listed issuers' public keys every hour, checks them, and publishes them to Secret Manager; the
  gateway reads them privately. Two alerts; a GitHub Actions fallback (`python -m onedoorai jwks`)
  ([OIDC agents and the key desk](google-cloud/oidc.md)).
- **The key desk: people get their own key by signing in.** `onedoorai login` (a browser sign-in with PKCE; `--device`
  where the provider allows it) puts the key in the operating system's keychain (`onedoorai[login]`), and
  `onedoorai run` hands it to a tool. One endpoint returns the caller's own key and nothing else; its own service, with
  no master key, database or admin access; 10 keys an hour a person, 30 requests a minute an address; a write-once
  audit object for every retrieval and refusal. Key-desk keys last `key_days` (7 by default, 1 to 30). On Google Cloud
  behind the internal load balancer at `keydesk.<domain>`; on the open edition the Compose profile `keydesk`.
- **Your own vLLM** ([your own vLLM](open-edition/own-models.md)): model provider `vllm`, with a `licence` required. On
  Google Cloud only at a private endpoint listed in `own_model_endpoints` (a public address is refused at plan), and
  Model Armor checks it as any other model. On the open edition, any endpoint you control, with an example Compose file
  for CPU and GPU. Certified `against vllm-0.34.0-cpu`.
- **Where each cost comes from**: every usage record says `cost_source` (`provider`, `configured` or `derived`), and
  `cost_basis` for a derived cost (an estimate, never a bill). The record's `schema` is 3; every version 2 field is
  unchanged ([usage records](concepts/usage-records.md#where-each-cost-comes-from)).
- **`db_max_connections` and `db_pool_per_instance`** (optional, unset by default): Cloud SQL's connection limit and
  LiteLLM's pool, used by the plan's connection check. Only outside 14 to 262131 is refused; above twice the tier's
  default is a warning. A change restarts Cloud SQL, and the plan says so
  ([the database's connections](google-cloud/operations.md#the-databases-connections)).
- **One live suite**: `live/run.py --edition google|open` writes each edition's results, each check `live` or
  `simulated`; only live passes make a level, and `levels.yml` opens a pull request with the level files
  ([how OneDoorAI is released](reference/releasing.md)).
- **Smaller additions**: a custom CA bundle and proxy settings for networks with TLS inspection (`CA_BUNDLE`,
  `HTTPS_PROXY`; [install anywhere](open-edition/install.md#on-premises-or-bare-metal)); provider keys only for the
  models a catalogue uses; `DOOR_LAYERS_IN_ORDER=1` runs the rule check and Presidio before the classifier (refusals by
  those two in 0.04 s instead of 1.5 s on a CPU, same verdicts); the `developer` Compose profile (the developers' door
  on the open edition, which refuses the master key as a caller's key); `onedoorai gate` refuses a used run id before
  it runs a suite; CI builds the classifier images on every change to what they are built from; every image carries a
  signed SBOM.

**Fixes, found by the release tests**

- The door said "Google identity tokens are not accepted here" for a token from an issuer that is not allowed.
- The gate gave a vLLM candidate no cost.
- `login --device` printed a traceback when the provider refused.
- Compose did not pass `DOOR_LAYERS_IN_ORDER`.
- The open edition's documentation said `docker compose up -d` after a settings change, which does not restart the
  door: restart the doors instead ([get started](open-edition/getting-started.md#teams-and-keys)).
- vLLM in the example Compose file needed more shared memory.
- `levels.yml` failed on every dispatch.

**Tested live**, 3 December 2026:

- **The open edition** on one Linux VM, with Keycloak 26.4.7 and a CPU vLLM 0.34.0: OIDC agents and every 401 case; the
  key desk, its refusals and its audit; `onedoorai login` on Windows 11 with the Windows Credential Manager; vLLM with a
  derived cost, a fallback and a gate run; a TLS-inspecting proxy; no secrets in about 600 lines of logs
  ([what was tested](open-edition/running.md#what-was-tested)).
- **The Google Cloud edition**: a v1.1.5 deployment from the onboarding repository upgraded to 1.1.6, every Google
  adapter again; OIDC agents with the published keys, key rotation and the issuer down; the key desk behind the
  internal load balancer; vLLM at a private endpoint; `db_max_connections`; no secrets in about 5,000 lines of logs
  ([security and testing](google-cloud/security.md#116-live-3-december-2026)).
- **Not tested live**: Entra ID, Okta and Auth0 (Community); the 3-hour "no keys published" alert (in place, not waited
  out); the `gemini` adapter's own check (Google answered 503 for its models all morning; one call to gemini-3.1-flash-lite through the proxy answered 200; its code is unchanged since 1.1.5, which it passed); the GPU
  profile.

## 1.1.5

2 December 2026. [Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.5).
`pip install onedoorai==1.1.5`. LiteLLM stays at 1.110.3; Inspect at 0.3.292. Additions are off unless chosen: a 1.1.4
deployment on Google Cloud upgraded with the same settings behaves as before, and its plan changes the images only.
Fourteen adapters are Certified for 1.1.5 by a live run ([levels](concepts/adapters.md#the-levels-in-115)). From
this release OneDoorAI is described as a governed LLM gateway and eval gate, built on LiteLLM and Inspect, that runs
anywhere: on Google Cloud, or on any Linux machine with Docker.

**Additions**

- **The open edition, on any Linux machine with Docker** ([open edition](open-edition/index.md),
  [install anywhere](open-edition/install.md)). `open/compose.yaml` runs the door with the
  open guardrail on every question and answer, its admin service, PostgreSQL for LiteLLM and the usage records,
  SeaweedFS for write-once evidence, and, in profiles, Ollama, the runner's jobs and the dashboard behind OIDC sign-in.
  Every port is on 127.0.0.1. OneDoorAI's own images are pinned by version tag (`1.1.5`), the third-party images
  (PostgreSQL, SeaweedFS, Ollama, oauth2-proxy) by digest. `open/setup.sh` makes the secrets with random values that
  are never printed. An example systemd timer runs the daily jobs.
- **`clouds/vm`**: the settings module in a Terraform root that only writes files: the door's LiteLLM config, and the
  runner's teams and keys lists. It refuses settings the VM cannot serve, with every reason. A team with `cloud: vm`
  needs no cloud project or service account ([settings](open-edition/settings.md)).
- **The open guardrail**, three layers on one bridge that fails closed, holds streamed answers until checked, and
  refuses with the layer and filter named ([the open guardrail](open-edition/guardrail.md)):
    - the rule check (`rules`): card numbers, UK bank details, IBANs with their check digits, UK National Insurance
      numbers, links to hosts not allowed, and narrowed injection phrases ("developer mode" alone no longer refuses);
    - Presidio (`presidio`), with spaCy `en_core_web_sm` in the image, threshold 0.5, and the public suffix list kept
      offline;
    - a prompt-injection classifier (`classifier`): Qwen3Guard-Gen-0.6B (Apache-2.0, in the classifier image), or Llama
      Prompt Guard 2 86M, which you download under its licence. It is a profile the operator chooses: off by default on
      a CPU-only machine (the `standard` door, as it takes seconds a call there), on in the `classifier` and `gpu`
      doors. When it is off, every usage record says `"prompt_injection": "off"`, and the dashboard shows
      **prompt injection not checked**.
- **What we measured, and why these defaults**: [guardrail findings](open-edition/guardrail-findings.md), with 154
  synthetic cases, five candidate classifier models (seven rows in its table, with their threshold variants), the
  recommended stack's results, the lessons, and the choice of write-once
  storage.
- **New adapters**, all Certified for 1.1.5: model providers `gemini` (the Gemini API) and `ollama`; evidence store
  `s3` (write-once by `If-None-Match: *`, with a write-once check; [evidence](open-edition/evidence.md)); a new kind,
  the key store, with `secret-manager` (the default, the key step's own code, Community) and `files`
  ([the key store](open-edition/key-store.md)); guardrails `rules`, `presidio` and `classifier`.
- **The runner's jobs on the open edition**: `onedoorai keys --teams` makes and updates the teams, budgets and limits from the
  settings; `onedoorai audit --store` writes the admin record to an evidence store.
- **New images**: `door`, `door-classifier`, `door-gpu` (the GPU profile: built and published, not tested live on a
  GPU; the classifier's speed on a T4 measured separately, [the GPU profile](open-edition/gpu.md)) and `runner-open`.
  The standard `gateway` image sets `CHECKPOINT_DISABLE=1`, so Prisma's command line no longer calls
  checkpoint.prisma.io when the gateway starts (the door images have it too).
- **The dashboard's first page is faster.** It reads 64 evidence documents at once, and starts reading when it starts.
  Measured with 1,000 runs: 3.7 s before, 1.2 s now (on Cloud Run, live: 16.9 s with 1.1.4, 6.6 to 10.5 s now). On
  Google Cloud an optional `dashboard.min_instances` (default 0) keeps instances running
  ([the first request](dashboard/running.md#the-first-request-to-a-fresh-instance)).

**Fixes, found by the release tests**

- **On Google Cloud, a token from the metadata server is kept** until 5 minutes before it expires, instead of being
  fetched for every call (the dashboard's parallel reads, and the gcs, bigquery and model-armor adapters).
- **`onedoorai gate --summaries` writes a summary file only for a run whose evidence the store accepted** (the Google
  Cloud edition's workflow already copied only stored summaries).
- **The scorecard's usage line says `--model-base-url`**, as the [evaluation page](evaluation/index.md) does.
- **The open edition's dashboard has its own evidence key, which may only read and list.** It had the runner's key,
  which may write, delete and administer the store. `open/setup.sh` now makes a second SeaweedFS identity for the
  dashboard, with Read and List only, and `open/compose.yaml` gives the dashboard that key
  (`secrets/dashboard-evidence-access-key` and `secrets/dashboard-evidence-secret-key`); with R2, give it an "Object
  Read only" token ([evidence](open-edition/evidence.md#the-dashboard-and-the-admin-record)). Tested on SeaweedFS
  4.56: the dashboard's key lists and reads; a write, a delete and a new bucket are refused (403); the runner's key
  still writes.
- **The release workflow** looked up image names in a way that read `door-classifier` as a subtraction, which stopped
  the first publish of 1.1.5 before any image was tagged or signed. It now looks them up by key, with a test.

**Tested live**, 2 December 2026:

- **The open edition** on one cloud Linux VM (4 vCPU, 16 GB, no GPU): the door with the classifier on the CPU and the
  standard door; Ollama, a fallback to the local model, and the Gemini API with a gate run; `clouds/vm` and the files
  key store; evidence in SeaweedFS and Cloudflare R2, write-once and locked; PostgreSQL usage records, budgets, the
  admin records and the systemd timer; the dashboard behind oauth2-proxy ([what was tested](open-edition/running.md#what-was-tested)).
- **The Google Cloud edition**: a v1.1.4 deployment upgraded to 1.1.5, its plan changing the images only, and the
  seven adapters of 1.1.4 passing again ([security and testing](google-cloud/security.md#115-live-2-december-2026)).
- **Not tested live**: the GPU profile.

## 1.1.4

2 December 2026. [Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.4).
`pip install onedoorai==1.1.4`. LiteLLM stays at 1.110.3. All seven adapters are Certified for 1.1.4 by a live run
([levels](concepts/adapters.md#levels)).

**Additions**

- **The OneDoorAI dashboard**: a read-only web view of the catalogue, every eval run with its scores, cost and `.eval`
  logs in Inspect View, the approvals and their pull requests, the guardrail scorecard per team, quality per pound,
  the retirement watch, one sample joined to its calls through the door, and the adapters' levels; with a JSON API. It
  writes nothing. Sign-in at the front door only: Identity-Aware Proxy on Google Cloud (platform setting `dashboard`,
  off by default), an OIDC proxy in Compose (`--profile dashboard`), or none on your own machine. New signed image
  `ghcr.io/fluxorsoft/onedoorai/dashboard` ([the dashboard](dashboard/index.md)).
- **A PostgreSQL cost sink and a files evidence store**, for any machine: adapters `postgres` and `files`, off by
  default. With `COST_SINK=postgres` the gateway also writes each usage record to PostgreSQL on a background thread, so
  the database never holds up or fails a call ([adapters](concepts/adapters.md#postgresql-and-files-for-any-machine)).
- **Keys follow the team file** (`keys_follow_team: true` in the catalogue, off by default): every deploy keeps existing
  team, person and agent keys' model lists in step with the team file, with no re-issue
  ([keys](concepts/teams-and-keys.md#keys-that-follow-the-team-file)).
- **The BigQuery reader** gives each record its time and takes an optional cap on the bytes a query may bill; the
  bigquery and postgres cost sinks can add records up themselves.
- **The bootstrap can remove the old repository's binding** when the identity provider moves to another repository
  (`REMOVE_OLD_BINDING=1`, off by default) ([a moved repository](google-cloud/onboarding.md#set-up)).
- **The runner image runs exactly the Inspect it is tested with** (0.3.292).

**Fixes**

- **A guardrail that cannot be asked made the door answer 500**, and the gate retry until its time ran out. The door now
  refuses such a call at once with `503` and the error type `guardrail_unavailable`; the call is still refused. The
  gate does not retry it, and records the run as an `error` ([guardrails](concepts/guardrails.md#when-the-guardrail-cannot-be-asked)).
- **A failed eval gate run raised the settings run's alert.** A gate run that does not pass now writes its own line,
  `eval gate run failed`; with `eval_gate`, the platform adds its own alert for runs that end without a verdict
  ([the eval gate](google-cloud/operations.md#the-eval-gate-eval_gate)).
- **A refused streamed answer was recorded with 0 tokens** when the provider's chunks carried no counts. The door now
  asks the provider for its usage at the end of every streamed chat, so the record has the provider's counts, thinking
  tokens included; new fields `usage_known` and `usage_from` say where they came from
  ([usage records](concepts/usage-records.md#real-counts-on-refused-streams)).
- **The evidence's `litellm_version` was null**: the gate now reads the version the door runs.
- **A call refused at the key (403) had no task id** in its usage record.
- **A gate run past a model's deadline recorded a generic run error**: its reason now says the deadline passed, and
  the run makes no call.
- **Changing only a suite's task or sample file did not need `evals.changed`** on the pull request: it now does.
- **The bootstrap kept an existing identity provider's repository condition**: run again with another repository, it
  replaces it and trusts only that one.
- **A guardrail adapter's refusal named the adapter twice.**
- **The evidence lock script failed at its very end without a terminal**: it now refuses at once.
- **The quickstart** now makes its first key with the admin API before the first call ([quickstart](quickstart.md)).

## 1.1.3

1 December 2026. [Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.3).
`pip install onedoorai==1.1.3`

**Fixes**

- **A streamed answer refused by the guardrail left no usage record.** The model had answered (and its tokens were
  spent) when Model Armor refused the held answer, but LiteLLM ran none of its logging hooks for it. Such a call now has
  one record (`ok: false`, `error_code` 400, the filters that matched, the tokens when the answer gave them); the caller
  sees the same refusal as before.
- **A streamed failure's record now matches a whole one's**: the provider model, `0` rather than null for tokens, cost
  and seconds, and LiteLLM's name for the error (`RateLimitError`, not `VertexAIError`).

**Additions**

- **The usage record names a refusal's filters** in a new field, `filters` (for example `["sdp"]`); null for every other
  call ([the usage record](reference/contract.md#6-the-usage-record)).
- **Settings schema 3: governed evaluation, as rules in files** (all optional; schema 2 settings plan unchanged): the
  catalogue's `evals:` block, a model's `status`, `suites` and `replaced_by`, a team model's own `suite`, and the eval
  team's `eval_keys:` ([settings versions](reference/contract.md#8-settings-versions)).
- **The Inspect plug-in, `pip install "onedoorai[inspect]"`**: every model call of an Inspect sample (the judge's too)
  carries the sample's own id as `X-Task-Id`, so each sample's usage records and cost join its `.eval` log; and
  `onedoorai.inspect.facts` gives Inspect the catalogue's prices
  ([evaluating](evaluation/index.md#one-id-per-sample-the-onedooraiinspect-plug-in)).
- **Adapters, chosen by name**: five kinds (model provider, guardrail, identity, cost sink, evidence store; the sixth,
  the key store, came in 1.1.5), each found through a Python entry point group. The Google Cloud edition's parts are the built-in adapters `vertex`,
  `model-armor`, `google`, `bigquery` and `gcs` (a new write-once evidence store). The core fails closed for every
  guardrail and never lets a cost sink fail a call. Model Armor's code moved to
  `onedoorai.adapters.guardrail.model_armor`; the old names still load it ([adapters](concepts/adapters.md)).
- **The eval gate, `onedoorai gate`**: runs a model's suites through the door with the eval team's keys, checks the
  thresholds, stores the evidence write-once, and writes a summary for every outcome. A model is approved in two
  reviewed steps: candidate, then `status: approved` ([the eval gate](evaluation/gate.md)).
- **Approval is for one evaluation configuration**: when the suites, the judge, the provider model or the guardrail
  change, approved models become stale, keep serving until a deadline in the settings, and are tested again
  ([states and deadlines](evaluation/states.md)).
- **The gate in the runner job**, off by default (`eval_gate`): inside the network, with the eval keys only the runner
  reads, and a write-once evidence bucket whose lock is its own step, run by a person
  ([running it](google-cloud/operations.md#the-eval-gate-eval_gate)).
- **The guardrail scorecard, `onedoorai/scorecard`**: attacks and normal questions; attacks stopped, false refusals,
  and the filters that refused ([the scorecard](evaluation/scorecard.md)).
- **The retirement re-test** (off unless a model says `replaced_by`): the replacement tested on the retiring model's
  suites and each affected team's own suite, with the cost per 1,000 samples, old and new ([the re-test](evaluation/retest.md)).
- **Governed evaluation in the onboarding template**, inert until turned on: `evals.yml`, `scorecard.yml` and an
  example eval team ([end to end](evaluation/end-to-end.md)).
- **Adapter levels**: written only from a live run's results; a release that calls an adapter Certified without its
  own live pass is refused ([levels](concepts/adapters.md#levels)).

## 1.1.2

30 November 2026. [Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.2).
`pip install onedoorai==1.1.2`

- **Fixed: a streamed call the provider refused left no usage record.** When a model's provider answered a streamed
  call with an error (a 429 when it is over its limit, a 503), LiteLLM reported it only to its proxy failure hook, which
  the usage record did not use. Every failed call now has one record (`ok: false`, with `error_code`), whole or
  streamed; the caller's error answer is not delayed.
- **A refusal names the guardrail and the filters that matched**: `Content blocked by Model Armor (modelarmor: sdp,
  pi_and_jailbreak)`, never the words that matched. The word `blocked` stays, as before
  ([the safety rule](reference/contract.md#3-the-safety-rule)).
- **The usage record's `cloud`** comes from the deployment's `GATEWAY_CLOUD`: `gcp` when it is not set (as before),
  `local` in the local Compose, which now also writes the usage record.
- **Model facts for evaluators** (`MODEL_INFO_ON=1`, off by default, the apps' door only): `GET /v1/model/info` answers
  with the calling key's models and a short list of facts; nothing else LiteLLM knows leaves. Evaluation tools such as
  Inspect then record cost.
- **The task id in LiteLLM's spend logs** (`TASK_IN_SPEND_LOGS=1`, off by default): the door sets LiteLLM's spend-logs
  metadata from `X-Task-Id` itself; callers still cannot send LiteLLM's headers, and the body is not changed.
- **New page: [evaluating through the door with Inspect](evaluation/index.md)**: the commands that work, a judge with
  its own key, task ids, refusals, free-tier limits, and Model Armor notes.

LiteLLM is still 1.110.3.

## 1.1.1: moved to fluxorsoft/onedoorai

29 November 2026. [Release on GitHub](https://github.com/fluxorsoft/onedoorai/releases/tag/v1.1.1).
`pip install onedoorai==1.1.1`

No functional change: the same code as 1.1.0, with new names and addresses only.

- The repository is now [github.com/fluxorsoft/onedoorai](https://github.com/fluxorsoft/onedoorai).
- The images are now at `ghcr.io/fluxorsoft/onedoorai/{gateway,runner,app}`. The 1.0.0 and 1.1.0 images stay at
  `ghcr.io/fluxorsoft/llm-gateway/...`.
- The `onedoorai` package on PyPI is published from it.
- Existing deployments from llm-gateway keep working as they are: no cloud resource, secret, service account or default
  changed. An onboarding repository moves by pointing its `uses:` line (and the `repository:` lines of its other
  workflows) at `fluxorsoft/onedoorai` and its pin at `v1.1.1`; its own identity pool is not affected, since it trusts
  the onboarding repository, not this one.

## Before 1.1.1

OneDoorAI was llm-gateway up to 1.1.0. That repository,
[fluxorsoft/llm-gateway](https://github.com/fluxorsoft/llm-gateway), stays as it is for readers of the book *One Door to
AI* and for existing deployments. 1.1.0 added the onboarding repository, the upgrade lane, keys made by LiteLLM, budget
alerts and cost reports, the developers' door, governance switches, and agents and tool servers; the
[Google Cloud edition](google-cloud/index.md) pages describe each.
