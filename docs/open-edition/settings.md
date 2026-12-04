---
title: "Settings on the open edition"
description: "clouds/vm turns the same settings files into the door's config and the runner's lists, and refuses what one VM cannot serve."
---

# Settings

The open edition reads the same settings as the Google Cloud edition: a catalogue and one file per team, checked by the
same rules (`core/settings`) ([rules as files](../concepts/rules-as-files.md)). What changes is how they are turned
into a running door.

## `clouds/vm`: settings to files

`clouds/vm` is a Terraform root that only writes files. It has no cloud provider and no remote state: run it where the
settings are.

```bash
terraform -chdir=clouds/vm init && terraform -chdir=clouds/vm apply -var settings_dir=/opt/settings-repo/settings
```

| File (under `open/generated/`) | What it is | Read by |
|---|---|---|
| `door/config.yaml` | the door's LiteLLM config: the models and the guardrail | the door, mounted read-only |
| `runner/teams.json` | the teams, their budgets and limits | `onedoorai keys --teams` |
| `runner/wanted.json` | the keys | `onedoorai keys --wanted` |

None of these holds a secret: the door's config names its keys by reference. A second apply with the same settings
changes nothing.

## The catalogue's open adapters

A schema 3 catalogue names the adapter of each kind ([adapters](../concepts/adapters.md)). The example settings
(`settings/open-example`) choose the open ones:

```yaml
schema: 3
key_maker: litellm
adapters:
  model_provider: ollama        # the default a row without `provider` gets; each model below names its own. Say it on
  identity: oidc                # the open edition, or the dashboard shows the Google Cloud defaults (vertex, google)
  guardrail: rules              # the open guardrail: rules, Presidio and (when switched on) the classifier
  cost_sink: postgres
  evidence_store: s3            # SeaweedFS in the Compose file, or Cloudflare R2; files for a folder
  key_store: files
models:
  gemini-3.5-flash:
    provider: gemini            # the Gemini API, with a paid-tier key
    locations: [global]
    review_by: "2027-02-01"
    price: {input: 0.3, output: 2.5}   # USD per million tokens: copy the provider's list price, and check it
  qwen3-0.6b:
    provider: ollama            # on the VM: ollama pull qwen3:0.6b && ollama cp qwen3:0.6b qwen3-0.6b
    locations: [local]
    review_by: "2027-06-01"
residency:
  on-machine:                   # the default here: nothing leaves the machines you run
    locations: [local]
  anywhere:
    locations: [local, global]
    approved_teams: [support]
limits:
  max_monthly_usd: 100
  max_key_days: 90
```

## A team on the VM: `cloud: vm`

A team with `cloud: vm` needs no cloud project and no service account:

```yaml
# The support team: Gemini, failing over to the local model.
cloud: vm
owner: support-leads@example.com
residency: anywhere
models:
  chat:
    model: gemini-3.5-flash
    locations: [global]
    fallback: local
  local:
    model: qwen3-0.6b
    locations: [local]
budget_monthly_usd: 20
limits: {rpm: 60, tpm: 200000}
keys: [1]
key_days: 30
```

Budgets, limits, keys and their life mean what they mean on any edition
([teams and keys](../concepts/teams-and-keys.md)). The usage record's `cloud` is `vm`.

## What the VM refuses

`clouds/vm` refuses settings one VM cannot serve, and lists every reason, as any settings plan does:

- a team without `cloud: vm` (since 1.1.7, a team file that names no cloud and lacks only `project` and
  `app_service_account` is told that a team on the open edition's machine says `cloud: vm` and needs neither);
- a Vertex AI model;
- an agent with a Google identity (on the VM, agents sign in by OIDC since 1.1.6: [identity](../concepts/identity.md));
- the Google Cloud adapters.

## The door's settings

The door's own settings are environment variables in `open/.env`:

| Setting | What it does | Read |
|---|---|---|
| `COMPOSE_PROFILES` | one door (`standard`, `classifier` or `gpu`), and any of `ollama` and `dashboard`; since 1.1.6 also `developer` (the developers' door) and `keydesk` (the key desk) | [what runs](index.md#what-runs) |
| `DOOR_LAYERS_IN_ORDER` | `1` (since 1.1.6, off by default): the rule check and Presidio first, the classifier only when they pass; same verdicts, faster refusals | [the open guardrail](guardrail.md#settings) |
| `COMPOSE_FILE`, `CA_BUNDLE`, `HTTPS_PROXY`, `HTTP_PROXY`, `NO_PROXY` | a corporate proxy and CA bundle, through `compose.corporate.yaml` (since 1.1.6, off by default) | [install anywhere](install.md#on-premises-or-bare-metal) |
| `ONEDOORAI_REPO`, `ONEDOORAI_SETTINGS` | your settings repository and its folder, mounted read-only | [get started](getting-started.md#set-it-up) |
| `URL_ALLOW` | the hosts links may name; empty on a new install, so every link is refused | [allow links](getting-started.md#allow-the-hosts-links-may-name) |
| `DOOR_GUARDRAILS`, `DOOR_CLASSIFIER`, `CLASSIFIER_*` | the guardrail's layers and the classifier | [the open guardrail](guardrail.md#settings) |
| `EVIDENCE_BUCKET`, `EVIDENCE_S3_ENDPOINT`, `EVIDENCE_S3_REGION` | the evidence store | [evidence](evidence.md) |
| `OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `DASHBOARD_*` | the dashboard's sign-in | [the dashboard](dashboard.md) |
