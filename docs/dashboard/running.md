---
title: "Sign-in and running it"
description: "How people sign in to the OneDoorAI dashboard, and how to run it on your machine, in Compose, on Google Cloud and on AWS."
---

# Sign-in and running it

## Sign-in

Sign-in happens at the front door, and there are no roles in the open dashboard: everyone signed in sees every page.
There is no in-app sign-in and there are no team-scoped views. Approvals never depend on the dashboard: they are pull
requests.

| `DASHBOARD_AUTH` | The front door | What the app checks on every request (but `/healthz`) |
|---|---|---|
| `iap` | Identity-Aware Proxy (Google Cloud edition) | IAP's signed header, with the `google` identity adapter: signature, issuer, audience and expiry |
| `identity` | any front door that passes a signed token | the token, verified by the identity adapter you name against the audience you set |
| `proxy` | an OIDC proxy such as oauth2-proxy | the request comes from the proxy's address and carries its user header; the dashboard must be reachable through the proxy only |
| `none` (the default) | nobody | the dashboard listens on a loopback address only (it refuses to start otherwise) and answers this machine only |

A refused request gets 401 (no sign-in, or a bad one) or 403 (not from the proxy, or not from this machine). The
client's address is the connection's own: a forwarded-for header never changes it.

## On your machine

```bash
pip install "onedoorai[dashboard,postgres]"
EVIDENCE_STORE=files EVIDENCE_DIR=/srv/evidence COST_SINK=postgres COST_SINK_DSN=postgresql://usage_reader:...@127.0.0.1/usage \
  onedoorai dashboard --settings path/to/onboarding/settings --adapters path/to/onedoorai/adapters
# http://127.0.0.1:8080  (no sign-in: this machine only)
```

`onedoorai dashboard --check` reads the settings and stops. Without an evidence store or a cost sink the pages still
answer, and say what is missing.

## In Compose

`local/compose.yaml` has the dashboard under the `dashboard` profile, off unless asked, behind oauth2-proxy:

```bash
export OIDC_ISSUER=https://id.example.com OIDC_CLIENT_ID=... OIDC_CLIENT_SECRET=... DASHBOARD_EMAIL_DOMAINS=example.com
export DASHBOARD_COOKIE_SECRET="$(python3 -c 'import os, base64; print(base64.urlsafe_b64encode(os.urandom(32)).decode())')"
export ONEDOORAI_REPO=/path/to/your/onboarding/clone ONEDOORAI_SETTINGS=settings ONEDOORAI_EVIDENCE=/path/to/evidence
docker compose -f local/compose.yaml --profile dashboard up -d
# http://127.0.0.1:4002  (oauth2-proxy signs you in; the dashboard itself has no published port)
```

- Register `http://127.0.0.1:4002/oauth2/callback` as the client's redirect address, and let only your email domain in
  (`DASHBOARD_EMAIL_DOMAINS`): a user of another domain signs in at the provider and is then refused (403).
- oauth2-proxy reads the provider's discovery document from inside its container, and your browser is sent to the same
  issuer, so the provider must be reachable at one address from both. For a test provider on your own machine, the
  [DASHBOARD page](https://github.com/fluxorsoft/onedoorai/blob/v1.1.8/docs/DASHBOARD.md#compose) gives the settings
  that split the two addresses.
- The clone and the evidence folder must be readable by the dashboard's user (65532). A clone made under a strict
  umask answers 500 on every page until `chmod -R go+rX`.
- Installed with pip rather than from the image, keep `opentelemetry-api` below 1.46: 1.46.0 breaks the telemetry of
  the FastAPI release the dashboard uses, and every request answers 500. Since 1.1.7 the `[dashboard]` extra requires
  `opentelemetry-api<1.46`, and the image pins 1.45.3.

The clone and the evidence folder are mounted read-only. Usage records come from PostgreSQL when `COST_SINK=postgres`
and `COST_SINK_DSN` are set, with a role that may only read.

## On Google Cloud

Platform setting `dashboard`, off by default; nothing is made without it:

```json
"dashboard": {"members": ["group:risk@example.com", "group:platform@example.com"]}
```

| Field | Default | |
|---|---|---|
| `members` | `[]` | who may sign in through IAP (`user:`, `group:`, `domain:`) |
| `domain` | `dashboard.<domain>` | its private name on the internal load balancer |
| `memory` | `2Gi` | |
| `maximum` | 2 | instances; none run while nobody is looking |
| `min_instances` | 0 | (since 1.1.5) instances kept running, so nobody waits for one to start; from 0 to `maximum` |
| `max_bytes` | 10 GiB | the most one usage query may bill; a bigger query is refused and bills nothing |
| `days` | 90 | how far back usage records are read |

What the platform makes: one Cloud Run service in the primary region only, its own service account, a backend service
with IAP on the existing internal load balancer, a host rule, a private DNS zone, and IAP access for `members`. The
deploy workflow builds the dashboard's image with the settings and their Git history baked in, and rebuilds it on every
settings change, so it shows the settings as last deployed and needs no access to GitHub. Its service account may read
the evidence bucket and the usage dataset, and run queries; it holds no key and cannot reach the admin service, the
database, Secret Manager or the LiteLLM admin API.

Before turning it on in a deployment bootstrapped with 1.1.3 or earlier, run `bootstrap.sh` again with the same
settings: since 1.1.4 it enables the IAP API, makes IAP's service agent and gives the deployer `roles/iap.admin` on the
gateway project, which the deploy needs to let `members` through. Then open `https://dashboard.<domain>` from inside
the network. A person who is not in `members` gets IAP's refusal.

If the primary region is down, the dashboard is down with it; the doors are not affected.

## On AWS

Platform setting `dashboard`, off by default. AWS has no Identity-Aware Proxy, so the dashboard sits behind
oauth2-proxy (`proxy` sign-in) and your own identity provider, with one NAT gateway for the proxy only.
[The dashboard on AWS](../aws/dashboard.md) has the settings, what it makes and costs, and the live test.

### The first request to a fresh instance

No instance runs while nobody is looking, so the first page after a quiet time takes a few seconds to start (5.9 s in
the live test of 1.1.4). With many runs there is one more wait: a new instance reads each run's evidence once (the runs
and guardrails pages need all of it). After that every page is fast, because evidence never changes and is kept in
memory.

Since 1.1.5 the dashboard reads 64 documents at once (`DASHBOARD_READERS`) and starts reading as soon as it starts
(`DASHBOARD_WARM`, on by default); a page asked meanwhile waits for that read.

| Where | 1,000 runs, the first `/runs` | 1.1.4 | 1.1.5 |
|---|---|---|---|
| The tests' fixture | a store answering in 50 ms a read | 3.7 s | 1.2 s; 0.45 s when the instance had started 5 s before the first request |
| Cloud Run, live | 1 vCPU, a new instance | 16.9 s | 6.6 to 10.5 s |

**`dashboard.min_instances`** (since 1.1.5, default 0) keeps instances running.

- **What it does**: it saves the instance's start, so nobody waits for one to start. It costs an instance that runs
  all the time: about US$50 a month for 1 vCPU and 512 MiB in a Tier 1 region with instance-based rates, more with the
  dashboard's default 2 GiB. Check Cloud Run's current prices for your region.
- **What it does not do**: Cloud Run gives an instance CPU only while it answers a request (`cpu_idle`), so the read
  started at start-up mostly waits for the first request, and a kept instance's first page still does the reading.
  In the live test the runs page took 8.4 s over 17 runs after the kept instance had been idle for ten minutes, and the
  API's runs 0.09 s after it.

In Compose, and on the [open edition](../open-edition/dashboard.md), the dashboard has its CPU all the time, so the
read finishes soon after a start.

## Inspect View

Each run's **Inspect View** link opens Inspect's own log viewer on that run's `.eval` files: a static, read-only bundle
that the dashboard makes on first use and serves behind the same sign-in. The `.eval` link downloads the file, to open
with `inspect view` on your own machine. `DASHBOARD_VIEW=off` keeps the download links only.

## Settings

Every setting is a flag of `onedoorai dashboard` or an environment variable, and `onedoorai dashboard --help` lists
them: the settings folder and their history, the adapters, the evidence store and the cost sink, the byte cap and the
days read, the address and port, the sign-in mode, Inspect View, the pounds-per-dollar rate (`DASHBOARD_GBP_PER_USD`),
and who to ask on the help page (`DASHBOARD_HELP_CONTACT`, else "your platform team"). Since 1.1.5:
`DASHBOARD_WARM` (on: read every run's evidence at start; off: on the first page that needs it), `DASHBOARD_READERS`
(documents read at once, default 64), and `EVIDENCE_STORE=s3` with `EVIDENCE_BUCKET`, `EVIDENCE_S3_ENDPOINT` and its
credentials ([evidence in S3-compatible storage](../open-edition/evidence.md)).
