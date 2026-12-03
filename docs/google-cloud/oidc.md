---
title: "OIDC agents and the key desk"
description: "On Google Cloud since 1.1.6: agents by OIDC with no internet route (the <name>-jwks job publishes the issuer's keys), key rotation, alerts and the GitHub Actions fallback; the key desk behind the internal load balancer; your own vLLM at a private endpoint."
---

# OIDC agents and the key desk

Since 1.1.6 agents can sign in with their own OIDC identity, and people can get their own key from the key desk
([identity: agents and people](../concepts/identity.md) says how both work on any edition). This page is what is
different on Google Cloud. Everything here is off unless chosen: a 1.1.5 deployment upgraded with the same settings
plans the images only (measured live: 0 to add, 5 to change, 0 to destroy).

![OIDC on Google Cloud: the hourly job publishes the issuer's keys to Secret Manager; the gateway reads them privately](../assets/images/12-oidc-google.png)

## Agents by OIDC, without an internet route

The gateway's network has no internet route, and gets none: no NAT. So the gateway never fetches from your provider.
Name the issuers whose agents it accepts in the platform's settings:

```hcl
agent_issuers = ["acme"]     # catalogue names with a door_audience; empty (the default) adds nothing
```

With the list empty, the default, there is no job, scheduler, secret or service account for it, and an upgrade plans
the images only.

### The `<name>-jwks` job, and why

A job of its own, `<name>-jwks` (the runner image), runs every hour, at :05, started by Cloud Scheduler. It has no VPC:
it uses Cloud Run's default internet access, so the gateway's network stays closed. It:

1. fetches only these issuers' discovery documents and keys (HTTPS only, no redirect to another host);
2. checks them: at most 64 KB, each key RSA or EC with a key id, public parts only, no private part in any key.
   Encryption keys (`use: enc`, such as the RSA-OAEP key a Keycloak realm serves by default) are left out and never
   published; a set with no signing key left is refused;
3. adds a new version of the secret `<name>-jwks-<issuer>` when they change. No change publishes nothing.

If any check fails, nothing is published and the refresh has failed. A key the provider stops serving stays published
for 7 days, so tokens signed before a rotation still verify; the newest 10 versions are kept. The gateway and the
developers' door read the latest version through Private Google Access (never the admin service). Only the runner's
service account can add a version, and every change is in Secret Manager's audit log. Google agents are not affected
by any of this.

### What the gateway checks

The same as on any edition ([what the door checks](../concepts/identity.md#what-the-door-checks)), against the
published keys only: the issuer allow-listed, the algorithm and signature, the audience, at most one hour of life, `exp`
and `nbf` within the leeway, and `(issuer, sub)` an agent in the agents' map and not stopped.

| Situation | What the gateway does |
|---|---|
| The provider is down; the job fails | keeps verifying with the last published keys; forged or unsigned tokens are still 401; the alert opens |
| No keys were ever published | an OIDC agent's call is a 503 `identity_unavailable`, never a pass; Google agents carry on |
| A token signed by a key not published yet | 401 "the token's key is not one of the issuer's keys"; the gateway makes no network call |

### Rotating an issuer's signing key

The gateway knows only the keys the job last published, so a token signed by a key the job has not yet seen is refused
until the next refresh, up to an hour later. **Publish a new key before it signs anything**:

1. In Keycloak, add the new key provider with a higher priority but `active` off (Keycloak serves a passive key in its
   key set without signing with it).
2. Wait for the next refresh, or run it at once: `gcloud run jobs execute <name>-jwks`.
3. Then turn `active` on.

Entra ID, Okta and Auth0 publish their next keys ahead of use. The retired key stays published for 7 days, so tokens it
signed still verify.

### Alerts

Two alerts: a refresh failed; no refresh has succeeded for 3 hours. In the live test the first opened about 3 minutes
after the issuer went down. The 3-hour alert is in place, but was not waited out in the live test.

### Where Cloud Run's default egress is not allowed

If your organisation's policy forbids Cloud Run's default egress (`run.allowedVPCEgress`), run the same step from a
scheduled GitHub Actions workflow instead: `python -m onedoorai jwks` with `JWKS_ISSUERS`, `JWKS_PROJECT` and
`JWKS_PREFIX`, as an identity allowed to add versions to those secrets.

## The key desk, behind the internal load balancer

It is on when the settings put a member on the key desk ([turn it on](../concepts/identity.md#turn-it-on)). It needs
`eval_gate`: the evidence bucket holds its audit objects. One Cloud Run service, `<name>-keydesk`, in the primary region,
behind the internal load balancer at `keydesk.<domain>`. The platform setting only tunes it:

```hcl
key_desk = { domain = "keydesk.llm.internal.example.com", min_instances = 0, maximum = 1 }   # every field optional
```

Its own service account may:

- read the `llm-key-<handle>` secret of each member on the key desk, and no other secret;
- create objects under `evidence/audit/keydesk-` in the evidence bucket, and not read, replace or delete any.

It has no role on the admin service, the database or the gateway. Members who also have a Google account keep reading
their own secret as before. Developers sign in with `onedoorai login` ([signing in](../concepts/identity.md#signing-in)),
and the leaver steps are the same on every edition ([when someone leaves](../concepts/identity.md#when-someone-leaves)).

## Your own vLLM at a private endpoint

A `vllm` model row is allowed only at a private endpoint the platform lists in `own_model_endpoints`; a public address
is refused at plan. The gateways reach it through the platform's network (VPC egress), so vLLM runs on a VM, GKE or
another service in that network or one peered to it, and Model Armor checks it as any other model, streams included:

```hcl
own_model_endpoints = [
  { name = "qwen", url = "https://vllm.models.corp.example.com", key_env = "VLLM_API_KEY_QWEN", key_secret = "vllm-qwen-key" },
]
private_dns_suffixes = ["models.corp.example.com"]
```

The rules, the key and the cost: [your own vLLM](../open-edition/own-models.md#on-google-cloud).

## What was tested

On 3 December 2026, on a v1.1.5 deployment upgraded to 1.1.6 from the onboarding repository: the same 401 cases as the
open edition, a stopped agent refused within 0.1 s; a token on a new key refused until the job published it, then both
keys answered; a key published while passive and then made active answered at once; with the issuer down, nothing
published, the alert about 3 minutes later, earlier tokens still answered, a forged signature and `alg: none` refused,
and the Google agent answered throughout. The firewall log showed no connection from the gateway's subnet to the
issuer. The key desk: the same cases as the open edition; its identity could read its members' keys only (the master
key, the database address, other secrets and the admin service refused); only the runner could add a JWKS version.
vLLM at a private endpoint: answer, stream, Model Armor refusing an injection, the reasoning; an unlisted endpoint
refused at plan ([security and testing](security.md#116-live-3-december-2026)).
