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

The eval gate works as on any edition ([governed evaluation](../evaluation/index.md)): its evidence goes to the `s3`
store, write-once ([evidence](evidence.md)), and its eval keys come from the key store ([the key store](key-store.md)).

## Security

- **Ports.** Every port is published on 127.0.0.1 only. Put your own TLS proxy (Caddy, nginx, a load balancer) in front
  of the door (4001) and the dashboard's sign-in (4002); never publish 4000.
- **Secrets.** These live in `open/.env` (0600), `open/secrets/` (0700) and `open/keys/` (0700, user 65532). None is in
  the Compose file, the images or the generated files. Encrypt the disk and back these up.
- **Signed images.** The door images are signed:

    ```bash
    cosign verify ghcr.io/fluxorsoft/onedoorai/door:1.1.5 \
      --certificate-identity-regexp '^https://github.com/fluxorsoft/onedoorai/' \
      --certificate-oidc-issuer https://token.actions.githubusercontent.com
    ```

- **Usage records.** The door's database role may only insert usage records, and the dashboard's may only read them.
- **Evidence.** The dashboard has its own evidence key, which may only read and list. `setup.sh` makes two SeaweedFS
  identities in `secrets/seaweedfs-s3.json`: the runner's (`evidence-access-key`, `evidence-secret-key`: Read, Write,
  List, Admin) and the dashboard's (`dashboard-evidence-access-key`, `dashboard-evidence-secret-key`: Read and List).
  With R2 or another hosted store, put a read-only token in the dashboard's two files (R2: an API token with "Object
  Read only", for the evidence bucket only) and the read and write token in the runner's ([evidence](evidence.md)).
- **Nothing at start-up.** Presidio's spaCy model and the classifier's model are in the images, so nothing is
  downloaded when the door starts. The Gemini API and Ollama are the door's only outbound calls.

## Upgrades and backups

- **Upgrades.** Pull the new release's images (in `open/compose.yaml`, OneDoorAI's own images are pinned by version
  tag and the third-party images by digest), apply `clouds/vm` again, then `docker compose up -d` and the key step. LiteLLM's database schema is migrated by the admin service on start.
- **Back up**:
    - the PostgreSQL volume (`pg_dump` the `litellm` and `usage` databases);
    - `open/.env`, `open/secrets/` and `open/keys/`;
    - the SeaweedFS volume, or use R2 with a bucket lock instead.

## What was tested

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
