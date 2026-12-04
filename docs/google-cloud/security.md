---
title: "Security and testing"
description: "The security model of the Google Cloud edition, and what was tested live, what was found and fixed, and what was not tested."
---

# Security and testing

## Security model

- **No internet route.** No NAT; Google is reached through Private Google Access, and private endpoints for the `eu`
  location and Model Armor. A compromised dependency has nowhere to send anything.
- **Predict only.** The gateway's identity can call models in team projects and do nothing else there. It can do so in
  every team's project: protect it, and keep the filter.
- **Keys are never in Terraform state or plans**: made by LiteLLM (`key_maker: litellm`) or in memory, written only to
  secrets by the key step; the database's password is sent with a write-only argument and never kept. Redis's password,
  and the trial CA's private key, are in the state; its bucket is private and versioned.
- **The image** is verified (cosign, keyless), pinned by digest, runs as a non-root user, and holds only LiteLLM's open
  source parts.
- **The salt key must never change**: it encrypts what LiteLLM keeps in the database.
- **Apps that could go round** must not hold `aiplatform` roles in their projects; `vpc_sc` puts a VPC Service Controls
  perimeter round every project (measured: enforced, every check passed).
- **Model Armor lowers the risk of a trick; it does not remove it.** Give apps and their tools only what they need.
- **Agents by OIDC keep the network closed** (since 1.1.6): the gateway never fetches from your identity provider. A job
  of its own, `<name>-jwks`, with no VPC, publishes the allow-listed issuers' public keys to Secret Manager, and only
  the runner can add a version ([OIDC agents and the key desk](oidc.md)).
- **The key desk** (since 1.1.6) holds no master key, database address or admin address; its identity may read only its
  members' key secrets and write audit objects it cannot read or delete ([the key desk](oidc.md#the-key-desk-behind-the-internal-load-balancer)).
- **GitHub Actions** can deploy to all these projects. Its identity is accepted only from one repository's `gateway`
  environment (protect it with reviewers), or, on a plan without environments, only from `main`.

Report a fault privately through
[GitHub's security advisories](https://github.com/fluxorsoft/onedoorai/security/advisories/new).

!!! note "1.0.0 was rebuilt on 22 November 2026"
    Hours after it first appeared. In the first build (gateway image `sha256:844ee672ac10...`) Model Armor read only the
    last block of user messages: system messages, earlier turns, tool results and embeddings input were not read, and
    neither was a model's reasoning. A check that was skipped, as for a very long text, counted as a pass, and a
    provider's tools were let through. We found this ourselves. If you pulled 1.0.0 that day, pull it again, and
    compare the digest.

## What was tested, and what was not

### 1.1.6, live, 3 December 2026

A v1.1.5 deployment from the onboarding repository was upgraded to 1.1.6: its plan was 0 to add, 5 to change, 0 to
destroy, and a second plan found nothing. Every Google adapter passed again
([adapters and levels](../concepts/adapters.md#the-levels-in-116)). Then the 1.1.6 switches were turned on:

- **OIDC agents with the published keys**: the same 401 cases as the open edition (an issuer not allowed, an unknown
  subject, a wrong audience, a person's token at the door, an expired token, a two-hour token), a stopped agent refused
  within 0.1 s. **Key rotation**: a token on a new key refused until the job published it, then both keys answered; a
  key published while passive and then made active answered at once. **The issuer down**: refresh failed, nothing
  published, the alert opened about 3 minutes later; earlier tokens still answered; a forged signature and `alg: none`
  refused; the Google agent answered throughout. The firewall log showed no connection from the gateway's subnet to
  the issuer.
- **The key desk** behind the internal load balancer: the same cases as the open edition; its identity can read its
  members' keys only (the master key, the database address, other secrets and the admin service refused); only the
  runner can add a JWKS version.
- **vLLM** at a private endpoint: answer, stream, Model Armor refusing an injection on the vLLM row, the reasoning; an
  unlisted endpoint refused at plan.
- **`db_max_connections`**: 300000 and 13 refused; 150 warned; 100 applied, a 22 s Cloud SQL update, 136 of 136 calls
  answered across it ([the database's connections](operations.md#the-databases-connections)).
- **Secrets in logs**: none in about 5,000 lines.

The open edition was tested live the same day ([what was tested](../open-edition/running.md#what-was-tested)).

Not tested live in 1.1.6: Entra ID, Okta and Auth0 (Community); the 3-hour "no keys published" alert (in place, not
waited out); the `gemini` adapter's own check (Google answered 503 for its models all morning; one call to gemini-3.1-flash-lite through the proxy answered 200; its code is unchanged since 1.1.5, which it passed).

### 1.1.5, live, 2 December 2026

A v1.1.4 deployment was upgraded to 1.1.5: its plan changed the images only, and a second plan found nothing. Vertex AI,
PostgreSQL, the files and Cloud Storage evidence stores, BigQuery, Model Armor and the Google identity adapter passed
again, each Certified for 1.1.5 ([adapters and levels](../concepts/adapters.md#the-levels-in-115)). The gateway no
longer calls `checkpoint.prisma.io` when it starts. The dashboard's first `/runs` over 1,000 runs took 6.6 to 10.5 s
(16.9 s with 1.1.4), and `dashboard.min_instances` kept instances running and went back to 0
([the first request](../dashboard/running.md#the-first-request-to-a-fresh-instance)). The open edition was tested
live the same day ([what was tested](../open-edition/running.md#what-was-tested)).

### The adapters, live, 1 and 2 December 2026

Each of the seven built-in adapters of 1.1.4 passed its live test for 1.1.4: `vertex`, `model-armor`, `google`, `bigquery` and
`gcs` against the real services from an onboarding repository, and `postgres` and `files` on a reference machine with a
real PostgreSQL. That is what makes each Certified ([adapters and levels](../concepts/adapters.md#levels)).

### 1.1.0, live, 24 and 25 November 2026

Trial size, two regions, two teams in their own projects, deployed from a private onboarding repository on GitHub Free.
Every switch was turned on and proven, and each run of each team's checks passed:

| | Measured |
|---|---|
| Upgrading a running 1.0.0 | `plan`: 0 to add, 5 to change (the images only), 0 to destroy; the 1.0.0 keys adopted, none revoked; plan again: no changes |
| Database copy | failover about 6 min, fail-back about 6 min, a new copy 7.5 min; checks passed on the promoted copy and after |
| Upgrade lane | one region about 5.5 min, the rest 3 min; a gateway that cannot start stopped it at the first region, traffic stayed on the last good revision |
| Key rotation | by pull request, twice; the app restarted onto the new key; a removed key's secret values disabled |
| Load (apps' door) | 72 of 72 at 0.8 a second: whole answer p50 1075 ms, p95 1420 ms; first streamed words p50 1168 ms, p95 1494 ms |
| Developers' door | first words 2.2 to 3.8 s; a region starting on demand 71 s for the first call, then 1.9 s; a person at their limit 422, the other carries on; 6 of 6 streamed Gemini calls recorded |
| Agents | identity token accepted, a stranger refused; the 4th call of a task refused; stop switch 2 s and 27 s in the two regions |
| Tools | the team's two tools, the agent's one; an injection in an argument and in an answer refused; about 0.36 s a tool call |
| Governance | a stricter team refused what the other may send; words kept only for the approved team; two admin records chained, a delete refused; the perimeter enforced with every check passing; a fresh install on your own keys |
| Alerts | a budget alert at 100 per cent; a price check drift alert (43.5 per cent, against a stand-in bill) |

Found by the live test, and fixed before the release (each with a test where one can be written):

- an apply after a database failover would have replaced the promoted copy, the live database: plans now refuse it,
  and `db_failback.sh` brings the data home;
- the deploy restarted only apps whose keys changed in the last commit of a push; a deploy step could pass with no
  checks run when a command at the head of a pipe failed;
- the developers' door: a backend timeout and a certificate change Google refuses; `/key/info` and `/mcp` missing from
  the load balancers' path lists; every Gemini API call refused (a person's key now carries the tools' names);
- team keys saw no tools; the calls-per-task cap counted a tool session's set-up; the usage record never named the tool;
- a tool server's name with a hyphen stopped every gateway at start (now refused by the settings' rules);
- keeping words made the team's dataset in the US: now the gateway's primary region;
- a fresh install with your own keys made its secrets before the key could be used (the agents' map secret did not use
  the key at all); a first install that failed partway could leave the database's password unknown
  (`db_password_round` renews it);
- `release-watch.yml` looked for GitHub Releases (the gateway has tags) and could propose an older release; it now opens
  an issue, or a pull request with a token. `rotate.yml` checks the settings itself (GitHub holds checks on a pull
  request made by Actions); `rotate --now` for a key that leaked;
- the bootstrap now gives the deployer BigQuery in team projects (keeping words) and, with `VPC_SC_POLICY`, the
  perimeter.

Known, and documented: the first usage record carrying a newly used field can reach Cloud Logging but not BigQuery while
BigQuery takes the new column; cancelling a deploy while it destroys can leave a Terraform lock (remove it only if no
other run holds it).

### 1.0.0

**The first build, on a real deployment**, trial size, 22 November 2026, LiteLLM 1.108.15: 29 checks as each of two
teams; both failovers; drift; key rotation; the alerts for models and for settings; BigQuery usage; 600 calls from one
client at 114 a second (`GET /v1/models`, median 165 ms, no errors); teardown.

**Every change** ([ci.yml](https://github.com/fluxorsoft/onedoorai/blob/v1.1.7/.github/workflows/ci.yml)): the image as
it ships, with the real LiteLLM, pretend models and a pretend Model Armor: what was shown to Model Armor, forbidden words
in every place a request can hold them, answers streamed and whole, skipped and failed checks, long requests. The same
tests fail on the first build's setup.

**The real Model Armor** in `europe-west2` and `europe-west1`: normal questions and answers count as a full check;
120,000 characters, in English and in Japanese, are checked whole; 300,000 come back as skipped, and are refused; an
injection after 119,000 harmless characters is found.

**Deployed whole** on 22 November 2026 from the published images (the runner with our settings added), trial size, two
regions: all 35 checks ([apps/check.py](https://github.com/fluxorsoft/onedoorai/blob/v1.1.7/apps/check.py)) as each of
the two teams, with real models and the real Model Armor; a streamed answer with a card number is blocked, and a clean
one passes; the settings plan finds no change. The failover, drift, rotation, alert and load tests above ran on the
first build, and were not repeated.

### Not tested

The loss of a whole Google Cloud region, production sizes, sustained load, your own certificates, Shared VPC and
on-premises callers, embeddings with a real model, and the drift schedule (its job was run by hand).
