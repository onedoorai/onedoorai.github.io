---
title: "Open edition"
description: "OneDoorAI on any Linux machine with Docker Compose: a VM in any cloud, an on-premises server, a workstation or a GPU machine. No cloud project, the same settings and rules, the open guardrail on every question and answer."
---

# Open edition

OneDoorAI on any Linux machine with Docker Compose, with no cloud project and no cloud account: a VM in any cloud, an
on-premises or bare-metal server, a workstation, or a machine with an NVIDIA GPU. It is protected from the first call,
and it uses the same settings files and the same rules as the [Google Cloud edition](../google-cloud/index.md). New in
1.1.5; 1.1.6 added agents by OIDC, the key desk, your own vLLM, the developers' door and a corporate proxy setting. This
site describes it at 1.1.8. 1.1.8 adds the AWS edition; for the open edition it brings fixes found on AWS that apply to
every edition (see [Releases](../releases.md)).

!!! tip "Install it"
    [Install anywhere](install.md) is the step-by-step guide: what you need, the differences for a cloud VM, your own
    servers, a workstation and a GPU machine, then the same steps for all of them. It was tested live on a cloud Linux
    VM (4 vCPU, 16 GB, no GPU).

- **The door**: the request filter and LiteLLM, with the [open guardrail](guardrail.md) on every question and every
  answer, streamed answers held until checked.
- **Team keys, budgets and limits**, made from the settings by the runner's key step.
- **Usage records in PostgreSQL**: the door's role may only insert them, the dashboard's may only read them.
- **The eval gate with Inspect**, and write-once evidence in S3-compatible storage: SeaweedFS on the VM, or Cloudflare
  R2 ([evidence](evidence.md)).
- **The read-only dashboard** behind OIDC sign-in ([the dashboard](dashboard.md)).

- **Agents by OIDC and the key desk** (since 1.1.6): agents sign in with their own OIDC identity, and people get their
  own key by signing in ([identity](../concepts/identity.md)).

Models: Gemini through the Gemini API, local models through Ollama, and since 1.1.6 your own vLLM ([models](models.md),
[your own vLLM](own-models.md)).

## When to choose it

| Choose the open edition when | Choose the Google Cloud edition when |
|---|---|
| you want one governed door without a cloud project, on a machine you already run | your teams' model calls should run in, and be billed to, each team's own Google Cloud project |
| one machine is enough for your traffic | you need two regions with automatic failover behind one private address |
| local models (Ollama) or the Gemini API serve your needs | you want Gemini on Vertex AI and Model Armor on every message |
| you want the guardrail to run on your own machines, with open-source layers | you want keyless delivery by GitHub Actions and the Google Cloud governance switches |

Both editions read the same catalogue and team files, are checked by the same rules (`core/settings`), write the same
usage record, and run the same eval gate. What differs is where things run and which adapters serve them. The open
edition runs on one machine, so there is no second region to fail over to (a team model can still fall back to another
of its models), and agents with a Google identity are refused: on the VM agents sign in by OIDC (since 1.1.6;
[what the VM refuses](settings.md#what-the-vm-refuses)).

## What runs

`open/compose.yaml` runs these services. Every port is published on 127.0.0.1 only. OneDoorAI's own images are pinned
by version tag (`1.1.8`), and the third-party images (PostgreSQL, SeaweedFS, Ollama, oauth2-proxy) by digest:

| Service | Image | What it does | Port (127.0.0.1 only) |
|---|---|---|---|
| `door` (profile `standard`) | `ghcr.io/fluxorsoft/onedoorai/door` | the door apps call; rule check and Presidio | 4001 |
| `door-classifier` (profile `classifier`) | `.../door-classifier` | the same, plus the prompt-injection classifier on the CPU | 4001 |
| `door-gpu` (profile `gpu`) | `.../door-gpu` | the same, classifier on an NVIDIA GPU (built and published, not tested live on a GPU) | 4001 |
| `door-developer` (profile `developer`, 1.1.6) | `.../door` | the developers' door: coding tools with a person's own key; the master key is refused (403) | 4003 |
| `door-admin` | `.../door` | LiteLLM's admin API, for the jobs only | 4000 |
| `postgres` | PostgreSQL 16 | LiteLLM's database, and the usage records (the `usage` database, the cost sink's two roles) | none |
| `seaweedfs` | SeaweedFS 4.56 | write-once evidence (S3 on 8333, inside the Compose network) | none |
| `ollama` (profile `ollama`) | Ollama | local models | none |
| `runner` (profile `jobs`) | `.../runner-open` | the jobs, run with `docker compose run --rm runner ...` | none |
| `dashboard`, `dashboard-signin` (profile `dashboard`) | `.../dashboard`, oauth2-proxy 7.7.1 | the dashboard, behind OIDC sign-in | 4002 |
| `keydesk` (profile `keydesk`, 1.1.6) | `.../door` | the key desk: a signed-in person's own key ([identity](../concepts/identity.md#people-and-the-key-desk)) | 4004 |

Exactly one door for apps runs (the developers' door can run beside it). Choose it, and the other profiles, with `COMPOSE_PROFILES` in `open/.env`
(`standard,ollama` by default). Which door to choose is a question of the
[prompt-injection classifier](guardrail.md#turning-the-classifier-on): off (`standard`), on the CPU (`classifier`), or
on a GPU (`gpu`).

To switch doors (from `standard` to `classifier`, say), stop and remove the running door before you start the new one.
Both listen on 4001, and `docker compose up -d` does not stop a service whose profile you took out, so the new door
cannot take the port:

```bash
docker compose stop door door-classifier door-gpu && docker compose rm -f door door-classifier door-gpu
sudo sed -i 's/^COMPOSE_PROFILES=standard/COMPOSE_PROFILES=classifier/' .env      # or edit .env
docker compose up -d
```

## What it costs

List prices; check them with your providers.

| Item | Cost |
|---|---|
| The machine | one machine; for example a cloud VM with 4 vCPU and 16 GB is about US$0.15 an hour at a public cloud's list price; on your own hardware, its running cost |
| Gemini API | the Gemini API's per-token price for your models |
| Ollama | the machine only |
| SeaweedFS | the machine's disk |
| Cloudflare R2 (instead) | free to 10 GB a month, no egress charge |
| Presidio and the rule check | about 0.4 GB of memory, 12 ms a check |
| The classifier on a CPU | about 3 GB of memory, seconds a call |
| A machine with an NVIDIA T4 ([GPU profile](gpu.md)) | roughly £250 to £350 a month when always on, by provider and region |

## In this section

| Page | What it holds |
|---|---|
| [Install anywhere](install.md) | step by step on a cloud VM, your own servers, a workstation or a GPU machine |
| [Get started](getting-started.md) | the short version: `setup.sh`, the first apply, allowing links, the first teams and keys |
| [Settings](settings.md) | `clouds/vm`, the catalogue's open adapters, `cloud: vm`, and what the VM refuses |
| [Models](models.md) | the Gemini API (with a paid key), Ollama and vLLM |
| [Your own vLLM](own-models.md) | a model you serve yourself on vLLM, behind the door (since 1.1.6) |
| [The open guardrail](guardrail.md) | the rule check, Presidio and the prompt-injection classifier |
| [Guardrail findings](guardrail-findings.md) | what we measured, and why these defaults |
| [The key store](key-store.md) | team keys and the platform's own keys in the `files` key store |
| [Evidence in S3 storage](evidence.md) | write-once evidence in SeaweedFS or Cloudflare R2, and locks |
| [The dashboard](dashboard.md) | the read-only dashboard behind oauth2-proxy |
| [The GPU profile](gpu.md) | the classifier on an NVIDIA GPU |
| [Running it](running.md) | the daily jobs, security, upgrades and backups |
