---
title: "Running the open edition"
description: "The daily jobs and their systemd timer, security, upgrades and backups on the open edition."
---

# Running it

## The jobs

Every job is one `docker compose run --rm runner <job>`:

| Job | Command | When |
|---|---|---|
| Teams and keys | `keys --teams ... --wanted ... --apply` | after every settings change, and daily (keys expire) |
| Budget levels | `budgets` | daily or hourly: one line per team (`ok`, `80`, `100`) |
| Admin record | `audit` | daily: what LiteLLM is set to, write-once in the evidence store (`evidence/audit/` in the bucket), chained day to day |
| Eval gate | `gate --aliases candidates` (or `--base <ref>`) | when the settings change: evidence in the store, summaries with `--summaries` |
| Retirement re-test | `retest plan --settings /srv/repo/<settings>` | when a model is retiring |

`open/systemd/` has an example timer that runs the daily jobs:

```bash
sudo cp open/systemd/onedoorai-jobs.* /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now onedoorai-jobs.timer
```

Their lines go to the journal (`journalctl -u onedoorai-jobs`): alert on `"level": "100"` and on a failed unit.

The admin record and the key desk write to the same evidence store: the key desk's events go to
`audit/keydesk-<time>-<id>/`, the admin record to `audit/<UTC time>/`. Since 1.1.7 `audit` reads only the admin-record
folders, so the chain continues past the key desk's events. In 1.1.6 it took the newest folder as the previous record,
and from the first key desk sign-in on, every run failed (HTTP 404).

With a judge on the machine's processor, run the gate with `--max-connections 1` and short judge instructions
([a judge on a CPU](../evaluation/notes.md#a-judge-on-a-cpu)).

The eval gate works as on any edition ([governed evaluation](../evaluation/index.md)): its evidence goes to the `s3`
store, write-once ([evidence](evidence.md)), and its eval keys come from the key store ([the key store](key-store.md)).

## Security

- **Ports.** Every port is published on 127.0.0.1 only. Put your own TLS proxy (Caddy, nginx, a load balancer) in front
  of the door (4001) and the dashboard's sign-in (4002); never publish 4000.
- **Secrets.** These live in `open/.env` (0600), `open/secrets/` (0700) and `open/keys/` (0700, user 65532). None is in
  the Compose file, the images or the generated files. Encrypt the disk and back these up.
- **Signed images.** The door images are signed:

    ```bash
    cosign verify ghcr.io/fluxorsoft/onedoorai/door:1.1.7 \
      --certificate-identity-regexp '^https://github.com/fluxorsoft/onedoorai/' \
      --certificate-oidc-issuer https://token.actions.githubusercontent.com
    ```

- **Usage records.** The door's database role may only insert usage records, and the dashboard's may only read them.
- **Evidence.** The dashboard has its own evidence key, which may only read and list. `setup.sh` makes two SeaweedFS
  identities in `secrets/seaweedfs-s3.json`: the runner's (`evidence-access-key`, `evidence-secret-key`: Read, Write,
  List, Admin) and the dashboard's (`dashboard-evidence-access-key`, `dashboard-evidence-secret-key`: Read and List).
  With R2 or another hosted store, put a read-only token in the dashboard's two files (R2: an API token with "Object
  Read only", for the evidence bucket only) and the read and write token in the runner's ([evidence](evidence.md)).
- **The key desk** (profile `keydesk`, since 1.1.6) has a third S3 identity (`keydesk-evidence-*`) that may only write
  its audit objects, is on its own network with the evidence store only, and reads the members folder read-only
  ([the key desk](../concepts/identity.md#people-and-the-key-desk)).
- **Nothing at start-up.** Presidio's spaCy model and the classifier's model are in the images, so nothing is
  downloaded when the door starts. The door's outbound calls are the model providers in the catalogue (the Gemini API,
  Ollama, your vLLM) and, with agents by OIDC, the identity provider's discovery and keys.
- **Behind a corporate proxy** (since 1.1.6, off by default): `open/compose.corporate.yaml` with `CA_BUNDLE` and
  `HTTPS_PROXY` ([install anywhere](install.md#on-premises-or-bare-metal)).

## Upgrades and backups

- **Upgrades.** Back up first (below). Pull the new release's images (in `open/compose.yaml`, OneDoorAI's own images
  are pinned by version tag and the third-party images by digest), stop the doors, apply `clouds/vm` again, then
  `docker compose up -d` (the new image tags recreate the doors, so they read the new config) and the key step.
  LiteLLM's database schema is migrated by the admin service on start. From 1.1.6 to 1.1.7, measured live on a door
  with 1.1.6 data: about a minute, every key and usage record kept, no database migration (LiteLLM is unchanged).
- **Generated files.** The doors mount the files in `generated/` with `create_host_path: false` (since 1.1.7). A file
  missing for a moment, during an apply while a door restarts, stops that container ("bind source path does not
  exist"), and its next start after the apply works. Before 1.1.7, Docker left an empty root-owned directory in its
  place and the apply failed. The safe order is always: stop the doors, apply, start them.
- **When PostgreSQL is down** the doors keep answering (a database never fails a call), but the usage records of those
  calls are not written, and are not retried when it returns: the door logs `llm cost sink failed` and keeps the
  record's line in its own log. Plan database restarts for a quiet moment.
- **Back up**:
    - the PostgreSQL volume (`pg_dump` the `litellm` and `usage` databases);
    - `open/.env`, `open/secrets/` and `open/keys/`;
    - the SeaweedFS volume, or use R2 with a bucket lock instead.

## What was tested

### 1.1.7, 4 December 2026

On one VM: the route of a new install on 1.1.6, the upgrade to 1.1.7 in place (back up, stop the doors, apply, start
them, the key step: about a minute, no migration), then the live suite (`live/run.py`):

- **OIDC**: 13 of 13 checks against Keycloak 26.4.7.
- **Adapters**: postgres, the files evidence store, the files key store, Ollama, the Gemini API, rules, Presidio, the
  classifier, S3 (SeaweedFS and Cloudflare R2) and vLLM (vllm-openai-cpu 0.34.0) all passed, so these are Certified
  for 1.1.7 ([levels](../concepts/adapters.md#the-levels-in-117)).

The Google Cloud adapters were not live-tested for 1.1.7, and stay Tested (1.1.6).

### 1.1.6, 3 December 2026

On one Linux VM with the release's images built there, Keycloak 26.4.7 as the identity provider and a CPU vLLM 0.34.0
(`Qwen/Qwen3-0.6B`):

- **OIDC agents**: a Keycloak agent answered; refused with 401 and the reason in the door's log: an issuer not allowed,
  an unknown subject, a wrong audience, a person's token at the door, an expired token, a two-hour token; a stopped
  agent refused at once, and answered again after `agents start` ([identity](../concepts/identity.md)).
- **The key desk**: a member gets exactly `{key, team, member}`; an unverified email, an outsider, a foreign issuer, an
  agent's token and a person with no allowed group refused; asking for another member returns your own key; no master
  key, database or admin service reachable from it; one write-once audit object per request, a delete refused even to
  the runner's admin identity. `onedoorai login` on Windows 11 with the browser and the Windows Credential Manager.
  Found: a token issued before a person was disabled still got their key for the rest of its life (295 s left); kept,
  and the leaver steps say to revoke the key first.
- **vLLM**: answer, stream, a card number refused, the reasoning checked, `cost_source: derived` with the exact cost,
  a fallback to Ollama with vLLM stopped; the gate with a vLLM candidate, its licence in the evidence
  ([your own vLLM](own-models.md)).
- **A TLS-inspecting proxy** (Squid with its own CA): Keycloak, the agent, the key desk and the Gemini API through it
  with the bundle; refused without it.
- **Secrets in logs**: none in about 600 lines.

Not tested live in 1.1.6: Entra ID, Okta and Auth0 (Community); the Gemini API's model calls (Google answered 503 all
morning; its code is unchanged since 1.1.5, which it passed).

### 1.1.5, 2 December 2026

The open edition was tested live on 2 December 2026 on one Linux VM (4 vCPU, 16 GB, no GPU) with `open/compose.yaml`
and the published image recipes, built on the VM:

- **The door with the classifier on a CPU**: all three layers on, the start-up self-test passed, 3.3 GB of memory, no
  outbound connection at start. A card number and personal data refused by name; injection attempts refused by the
  classifier and the rule check; a streamed answer carrying a National Insurance number refused with nothing sent;
  normal questions answered. About 5 seconds a check on that CPU. One attack passed every layer
  ([known limit](guardrail-findings.md#known-limit-seen-in-the-release-test)).
- **The standard door** (classifier off): every record says `prompt_injection: "off"`, and the dashboard says so.
- **Models**: Ollama, a fallback to the local model, Gemini through the Gemini API, a gate run with a Gemini candidate
  and judge ([models](models.md#what-was-tested)).
- **Keys and settings**: `clouds/vm` writes the files; the files key store (folders 0700, files 0600); a second plan
  changes nothing; settings meant for Google Cloud refused with their reasons.
- **Evidence**: SeaweedFS and Cloudflare R2, write-once and locked ([evidence](evidence.md#what-was-tested)).
- **PostgreSQL** usage records (the writer cannot read, the reader cannot write); the admin records chained; budgets
  and the systemd timer; the dashboard behind oauth2-proxy with OIDC sign-in, a forged email header replaced.

The dashboard's own evidence key, a fix in 1.1.5, was tested on SeaweedFS 4.56: it lists and reads; a write, a delete
and a new bucket are refused (403); the runner's key still writes.

Not tested live: the GPU profile ([the GPU profile](gpu.md)).
