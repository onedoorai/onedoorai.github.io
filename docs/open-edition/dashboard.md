---
title: "The dashboard on the open edition"
description: "The read-only dashboard behind oauth2-proxy with OIDC sign-in, reading the S3 evidence store and PostgreSQL."
---

# The dashboard on the open edition

The read-only [OneDoorAI dashboard](../dashboard/index.md) runs under the `dashboard` profile of `open/compose.yaml`,
behind oauth2-proxy with OIDC sign-in. Any OIDC provider will do. It reads the settings, the evidence store and the
usage records, and writes nothing.

## How it is wired

- **Two services.** `dashboard` (the app, no published port) and `dashboard-signin` (oauth2-proxy 7.7.1, on
  127.0.0.1:4002). oauth2-proxy is the only way in.
- **The app trusts the proxy only.** `DASHBOARD_AUTH=proxy`: the dashboard answers only oauth2-proxy's address on its own
  Compose network (`DASHBOARD_PROXY_FROM`), and takes the person from the proxy's user header
  (`X-Forwarded-Email`). oauth2-proxy sets that header itself: a caller's own is replaced.
- **Its data.** The settings folder of your settings repository (mounted read-only); evidence from the `s3` store with
  the dashboard's own key, which may only read and list (`secrets/dashboard-evidence-access-key` and
  `secrets/dashboard-evidence-secret-key`, made by `setup.sh`; [evidence](evidence.md#the-dashboard-and-the-admin-record));
  usage records from PostgreSQL with the reader role, which may only read them.
- **Name the open adapters.** The catalogue should name its `model_provider` and `identity` (the example says
  `ollama` and `oidc`): without them the dashboard shows the Google Cloud defaults (`vertex`, `google`)
  ([settings](settings.md#the-catalogues-open-adapters)).
- **Its libraries.** `opentelemetry-api` 1.46.0 breaks the telemetry of the FastAPI release the dashboard uses, so every
  request answered 500 on a fresh install. Since 1.1.7 the dashboard image pins 1.45.3, and the package's `[dashboard]`
  extra requires `opentelemetry-api<1.46`.

## Turn it on

You need an OIDC client at your provider and a DNS name with TLS in front of port 4002.

1. Add `dashboard` to `COMPOSE_PROFILES` in `open/.env`.
2. Set the sign-in in `open/.env`: `OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `DASHBOARD_EMAIL_DOMAINS`
   (only these email domains get in), `DASHBOARD_COOKIE_SECRET` (32 random bytes, URL-safe base64), and `DASHBOARD_URL`
   (the address people open, for the redirect).
3. Register `<DASHBOARD_URL>/oauth2/callback` as the client's redirect address.
4. `docker compose up -d`.

A person whose email is not in `DASHBOARD_EMAIL_DOMAINS` signs in at the provider and is then refused (403).

## Prompt injection not checked

On the open edition, every usage record says whether the door checked prompt injection: `prompt_injection` is `off`, or
the classifier's model. The dashboard's guardrails page counts, per team, the calls that went through a door with its
classifier off, and marks the team in amber: **prompt injection not checked**. Its data comes from the cost sink
(PostgreSQL adds these up itself). See [the open guardrail](guardrail.md#refusals).

## The first page after a start

With many runs, the dashboard reads each run's evidence once, then keeps it in memory, since evidence never changes.
Since 1.1.5 it reads 64 documents at once and starts reading as soon as it starts. In Compose the dashboard has its CPU
all the time, so that read finishes soon after a start ([the first request](../dashboard/running.md#the-first-request-to-a-fresh-instance)).

## Tested

In the live test of 1.1.5: the dashboard behind oauth2-proxy with OIDC sign-in, a forged email header replaced; the
standard door's calls marked **prompt injection not checked**. Its own evidence key was tested on SeaweedFS 4.56: it
lists and reads; a write, a delete and a new bucket are refused (403).
