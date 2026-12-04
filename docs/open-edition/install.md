---
title: "Install anywhere"
description: "Run OneDoorAI outside Google Cloud, step by step: what you need, the differences for a VM in any cloud, your own servers, a workstation and an NVIDIA GPU machine, then setup.sh, settings, keys, Compose, first checks, evidence, the dashboard, the timer, upgrades and backups."
---

# Install anywhere

The open edition runs on any Linux machine with Docker: a VM in any cloud, an on-premises or bare-metal server, a
workstation, or a machine with an NVIDIA GPU. The steps are the same everywhere; only a few things around them differ.
This page gives what you need, the differences for each kind of machine, then the common steps, exactly as release
1.1.7 does them.

!!! note "What was tested"
    The 1.1.7 release test ran the open edition end to end on one VM: the route of a new install on 1.1.6, the
    upgrade to 1.1.7 in place, then the live suite, with Keycloak, a CPU vLLM, SeaweedFS and Cloudflare R2
    ([what was tested](running.md#what-was-tested)). The 1.1.6 release test ran the open edition live again on one Linux VM, with Keycloak, a CPU vLLM and a
    TLS-inspecting proxy ([what was tested](running.md#what-was-tested)). The 1.1.5 release test ran the open edition live on one cloud Linux VM (4 vCPU, 16 GB, no GPU), with the standard
    door and the classifier door ([what was tested](running.md#what-was-tested)). Your own servers and a workstation
    are the same kind of machine to OneDoorAI: Linux with Docker. The `door-gpu` image is built and published, but has
    not been tested live on a GPU ([the GPU profile](gpu.md)).

## What you need

- **Linux on x86_64**, with Docker Engine and its Compose plugin, Terraform 1.11 or later, and Git.
- **A user in the `docker` group**, who can also use `sudo`. That user runs `docker compose`; `setup.sh` runs once with
  `sudo`.
- **Model access**: a Gemini API key on a **paid tier** ([models](models.md)), and Ollama for local models (in the
  Compose file). The door reads the Gemini key from the key store when it starts, and a door whose key cannot be read
  does not start, so you add it before the first `docker compose up`. The same holds for every hosted-model key the
  catalogue names: the door and the admin service keep restarting until each one is stored. That is on purpose, so a
  door never starts half-configured; store the key, or take the model out of the catalogue, and they start.
- **For the dashboard**: an OIDC client at any OIDC provider, and a DNS name with TLS in front of port 4002.

### Size

Choose the door first: it decides the size. The classifier is the prompt-injection layer of the
[open guardrail](guardrail.md#turning-the-classifier-on), and you choose it with a profile.

| Door (profile) | Classifier | Machine | Memory | Disk |
|---|---|---|---|---|
| `standard` (the default) | off: every usage record says `prompt_injection: "off"` | 4 vCPU and 16 GB, with Ollama and a small model | as the machine | 30 GB |
| `classifier` | on, on the CPU: about 5 seconds a check on 4 vCPU | the same | about 3 GB more (3.3 GB measured for the door in the release test) | 40 GB: the image is about 2.3 GB bigger |
| `gpu` | on, on an NVIDIA GPU: about 0.36 s a check on a T4 (measured separately) | one NVIDIA GPU; one T4 (16 GB) holds the model with room to spare (1.2 GB peak) | as the machine | add room for the `door-gpu` image: about 5 GB to download, 8.8 GB on disk |

### Ports

Every port is published on 127.0.0.1 only, so nothing is reachable from outside the machine until you put your own
TLS proxy in front.

| Port | What | Put behind your TLS proxy |
|---|---|---|
| 4001 | the door, what apps call | yes |
| 4002 | the dashboard's sign-in (oauth2-proxy), with the `dashboard` profile | yes |
| 4000 | LiteLLM's admin API, for the jobs only | **never** |

## Where it runs: the differences

Read the section for your machine, then follow [the common steps](#the-common-steps).

### A VM in any cloud

- **Open only what you need.** The ports are on 127.0.0.1, so the VM needs only its TLS port open, and only to the
  networks your apps and people are on. Never open 4000.
- **Put TLS in front** with your own reverse proxy (Caddy, nginx, or your cloud's load balancer), forwarding to
  127.0.0.1:4001 for the door and 127.0.0.1:4002 for the dashboard.
- **Keep it private where you can**: for example, no public IP, with people reaching it through a bastion host or a VPN,
  and apps on the same private network.
- **Encrypt the disk.** `open/.env`, `open/secrets/` and `open/keys/` hold every secret ([security](running.md#security)).
- A machine with 4 vCPU and 16 GB is about US$0.15 an hour at a public cloud's list price; check your provider's prices.

### On-premises or bare metal

- The machine is Linux with Docker, as above: the same steps, the same ports, the same TLS proxy in front.
- **Outbound access.** The door's outbound calls are the model providers in the catalogue (the Gemini API, Ollama, your
  vLLM) and, with agents by OIDC, the identity provider's discovery and keys; Presidio's and the classifier's
  models are in the images, so nothing is downloaded when the door starts. Pulling the images (GHCR, Docker Hub,
  quay.io) and Ollama's models does need access.
- **Behind an HTTP(S) proxy, or TLS inspection**: give Docker's daemon your proxy settings so it can pull the images
  (Docker's own documentation shows how). Since 1.1.6 the containers can use a proxy and a corporate CA bundle too,
  off by default: name the overlay `open/compose.corporate.yaml` in `open/.env`:

    ```sh
    COMPOSE_FILE=compose.yaml:compose.corporate.yaml
    CA_BUNDLE=/etc/onedoorai/ca-bundle.pem
    HTTPS_PROXY=http://proxy.corp.example.com:3128
    HTTP_PROXY=http://proxy.corp.example.com:3128
    # NO_PROXY=localhost,127.0.0.1,postgres,seaweedfs,door,...   the default lists the stack's own services
    ```

    - **The bundle replaces the default roots.** Put your corporate CA and the public roots in one PEM file:
      `cat /etc/ssl/certs/ca-certificates.crt corp-ca.pem | sudo tee /etc/onedoorai/ca-bundle.pem`. Every container
      that calls out (the doors, the admin service, the runner, the key desk, the dashboard and its sign-in) gets it
      read-only as `SSL_CERT_FILE` and `REQUESTS_CA_BUNDLE`.
    - **The proxy** carries the model providers' calls (Gemini), the identity provider's discovery and keys, and S3 (R2
      or another hosted store). Add a vLLM server or an identity provider inside your network to `NO_PROXY`.
    - Without `CA_BUNDLE` set, Compose stops with a message naming it: the overlay never runs with an empty bundle.
    - Tested live in 1.1.6 with a TLS-inspecting proxy (Squid with its own CA): Keycloak, an agent, the key desk and
      the Gemini API through it with the bundle; refused without it.

    With Ollama only, the door needs no outbound access.

- **Without internet access**: the release has no offline installer. The images and Ollama's models must be reachable,
  or mirrored where the machine can reach them. OneDoorAI's images are pinned by version tag (`1.1.7`) and the
  third-party images by digest, so a mirror must serve the same tags and digests, and pointing the Compose file at a
  mirror is a change you own.

### A workstation or laptop, to try it

- **Just trying the door?** [The quickstart](../quickstart.md) runs `local/compose.yaml` on any machine with Docker and
  Compose: the published gateway image with two pretend models, no keys, no cloud account and no cost.
- **Trying the open edition itself** on a Linux workstation: follow the common steps. The standard door is the one to
  choose without a GPU. For the dashboard on `http://127.0.0.1:4002` on your own machine only, set
  `DASHBOARD_COOKIE_SECURE=false` in `open/.env` (the Compose file's own note: `false` only for http on your own
  machine).
- When you are done, `docker compose down -v` removes the containers and their volumes.

### A machine with an NVIDIA GPU

- **The host needs** the NVIDIA driver, version **580 or newer** (CUDA 13), and the NVIDIA Container Toolkit.
- **Choose the `gpu` door**: `COMPOSE_PROFILES=gpu,ollama` in `open/.env` (step 4). Compose reserves one GPU for it.
- **Room for its image**: about 5 GB to download and 8.8 GB on disk.
- **Not tested live on a GPU.** The `door-gpu` image (torch 2.14.1 built for CUDA 13.0) is built and published with
  each release; the classifier's speed on a T4 was measured separately ([the GPU profile](gpu.md)). Check it with the
  first checks below before you rely on it: at start the classifier runs a self-test, and if it fails the door logs
  `door guardrail self-test failed` and refuses every call with 503.

## The common steps

The paths below are the ones the release uses: the code in `/opt/onedoorai` (the example systemd unit expects
`/opt/onedoorai/open`) and your settings repository in `/opt/settings-repo`. Run the commands as the user in the
`docker` group. The settings target is called `vm` (`clouds/vm`, `cloud: vm`): the name means "one machine", any
machine.

### 1. Get the release

```bash
sudo mkdir -p /opt/onedoorai /opt/settings-repo && sudo chown "$USER": /opt/onedoorai /opt/settings-repo
git clone --branch v1.1.7 https://github.com/fluxorsoft/onedoorai /opt/onedoorai && cd /opt/onedoorai/open
```

The first line makes the two folders yours before you clone. Cloned with `sudo`, they would be root's, and git refuses
to work in a repository another user owns ("dubious ownership"). Clone your settings repository into
`/opt/settings-repo` the same way, as yourself.

### 2. Run `setup.sh`

```bash
sudo ./setup.sh                                   # .env, secrets/ and keys/ with random values, never printed
```

It makes what the Compose file needs, once, and never overwrites a file that is there:

| What | Mode and owner | What it holds |
|---|---|---|
| `open/.env` | 0600, the user who ran `sudo` | `COMPOSE_PROFILES=standard,ollama`, LiteLLM's master and salt keys, the database password, `EVIDENCE_BUCKET=evidence` |
| `open/secrets/` | 0700; its files 0644 inside the closed folder, each mounted into a container that runs as its own user | the usage records' writer and reader passwords and connection strings; the SeaweedFS identities (`seaweedfs-s3.json`) and their keys |
| `open/keys/` | 0700, the containers' user 65532 | the [files key store](key-store.md) |
| `open/generated/` | 0755, the user who ran `sudo` | nothing yet: `clouds/vm` writes the door's config here; it holds no secret |

The two evidence identities in `secrets/seaweedfs-s3.json`:

- **the runner's** (`evidence-access-key`, `evidence-secret-key`): Read, Write, List and Admin. It writes evidence and
  makes the bucket.
- **the dashboard's own** (`dashboard-evidence-access-key`, `dashboard-evidence-secret-key`): Read and List only. The
  dashboard can never write, delete or administer the store.

### 3. Put the model key in the key store

The Gemini API key is the platform's own key. Put it in once, as the containers' user, without it appearing in your
shell history ([the key store](key-store.md#the-platforms-own-keys)):

```bash
sudo install -d -m 0700 -o 65532 -g 65532 keys/platform keys/platform/gemini-api-key
read -rs KEY && printf '%s' "$KEY" | sudo install -m 0600 -o 65532 -g 65532 /dev/stdin keys/platform/gemini-api-key/1; unset KEY
```

Use a paid-tier key: on the free tier, Google may use what is sent to improve its products, so never send real data
with a free key ([models](models.md)).

### 4. Settings and the door's config

Your settings repository is a copy of `settings/open-example`: every team says `cloud: vm`, and the catalogue chooses
the open adapters, including its model provider and identity ([settings](settings.md)):

```yaml
schema: 3
adapters: {model_provider: ollama, guardrail: rules, identity: oidc, cost_sink: postgres, evidence_store: s3, key_store: files}
```

Point `open/.env` at it, choose the door with `COMPOSE_PROFILES`, then let `clouds/vm` write the door's config:

```bash
echo 'ONEDOORAI_REPO=/opt/settings-repo' | sudo tee -a .env > /dev/null
echo 'ONEDOORAI_SETTINGS=settings' | sudo tee -a .env > /dev/null
# COMPOSE_PROFILES in .env: one door (standard | classifier | gpu), and any of ollama, dashboard
terraform -chdir=../clouds/vm init && terraform -chdir=../clouds/vm apply -var settings_dir=/opt/settings-repo/settings
```

`clouds/vm` only writes files (`generated/door/config.yaml`, `generated/runner/teams.json` and
`generated/runner/wanted.json`), with the same rules as the Google Cloud edition. It refuses settings one machine
cannot serve, and lists every reason ([what the VM refuses](settings.md#what-the-vm-refuses)).

### 5. Start it

```bash
docker compose up -d                              # PostgreSQL, SeaweedFS, the admin service, the door, Ollama
docker compose exec ollama ollama pull qwen3:0.6b && docker compose exec ollama ollama cp qwen3:0.6b qwen3-0.6b
```

Exactly one door runs, the one `COMPOSE_PROFILES` names. The copy gives the local model a name without `:`, which the
catalogue needs.

### 6. Teams and keys

```bash
docker compose run --rm runner keys --teams /srv/generated/runner/teams.json --wanted /srv/generated/runner/wanted.json            # what would change (exit 2)
docker compose run --rm runner keys --teams /srv/generated/runner/teams.json --wanted /srv/generated/runner/wanted.json --apply    # make it so
```

The teams are made or updated in LiteLLM with their models, monthly budget and limits. Keys are made, kept, rotated
and deleted as the settings say, and their values written only to the files key store. A team that is not in the
settings is reported, never deleted.

### 7. First checks

```bash
docker compose ps                                                   # every service up; one door
curl -s http://127.0.0.1:4001/health/readiness                      # the door answers, without a key
export LLM_KEY="$(sudo cat keys/support/llm-gateway-key/1)"        # a team's key: its newest version (1 on a new install)
curl -s http://127.0.0.1:4001/v1/models -H "Authorization: Bearer $LLM_KEY"           # the team's models only
curl -s http://127.0.0.1:4001/v1/chat/completions -H "Authorization: Bearer $LLM_KEY" \
  -H "Content-Type: application/json" -d '{"model": "support-local", "messages": [{"role": "user", "content": "Hello"}]}'
```

With the example settings, the `support` team's models are `support-chat` (Gemini) and `support-local` (the local
model); the call above uses the local one, which costs nothing. Every call leaves a usage record in PostgreSQL. Apps
call the door the same way on every edition ([the contract](../reference/contract.md)). Give each app its own team's key
through your own secret delivery, never the whole `keys/` folder.

### 8. Allow the hosts links may name

!!! warning "A new install refuses every link until you allow its host"
    The rule check refuses every link, in questions and in answers, whose host is not in `URL_ALLOW`, and `URL_ALLOW`
    is empty on a new install: `Content blocked by rules (rules: link_not_allowed)`.

```bash
echo 'URL_ALLOW=docs.example.com,www.example.com' | sudo tee -a .env > /dev/null
docker compose up -d                              # the door starts again with the new list
```

Hosts are comma-separated and exact: `docs.example.com` does not allow `www.example.com`.

### 9. Evidence storage

The eval gate and the admin record store their evidence write-once. Choose one store:

- **SeaweedFS, the default**, on the same machine, in the Compose file. Make the bucket with Object Lock and a default
  retention, with the runner's key (it may make buckets); the commands are on [evidence](evidence.md#seaweedfs-s3-object-lock).
- **Cloudflare R2, or another S3-compatible store** that honours a conditional write (`If-None-Match: *`). Set
  `EVIDENCE_S3_ENDPOINT` and `EVIDENCE_S3_REGION` in `open/.env`, put a read and write token in the runner's two secret
  files and a read-only token in the dashboard's two (R2: an API token with "Object Read only", for the evidence bucket
  only), and add a bucket lock rule ([Cloudflare R2](evidence.md#cloudflare-r2)).

Then check, once, that the store is write-once, before it holds evidence:

```bash
docker compose run --rm --entrypoint python runner -m onedoorai.adapters.evidence_store.s3 check
# {"message": "s3 write-once check", "write_once": true, ...}     exit 0; false and exit 1: do not use this store
```

### 10. The dashboard

The read-only dashboard runs behind oauth2-proxy with OIDC sign-in ([the dashboard](dashboard.md)):

1. Add `dashboard` to `COMPOSE_PROFILES` in `open/.env`.
2. Set `OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `DASHBOARD_EMAIL_DOMAINS` (only these email domains get
   in), `DASHBOARD_COOKIE_SECRET` (32 random bytes, URL-safe base64) and `DASHBOARD_URL` (for example
   `https://dashboard.example.com`) in `open/.env`.
3. Register `<DASHBOARD_URL>/oauth2/callback` as the client's redirect address, and put your TLS proxy in front of
   127.0.0.1:4002.
4. `docker compose up -d`.

The dashboard reads the evidence with its own key (Read and List only), and the usage records with a database role
that may only read them.

### 11. The daily jobs

The example systemd timer runs the key step, the budget levels and the admin record once a day:

```bash
cd /opt/onedoorai
sudo cp open/systemd/onedoorai-jobs.* /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now onedoorai-jobs.timer
```

If your clone is not in `/opt/onedoorai`, set `WorkingDirectory` in `onedoorai-jobs.service` to your `open/` folder
first. The jobs' lines go to the journal (`journalctl -u onedoorai-jobs`): alert on `"level": "100"` and on a failed
unit. The eval gate and the retirement re-test run when the settings change ([running it](running.md#the-jobs)).

After a settings change: stop the doors, apply `clouds/vm`, start them, then the key step. The doors read the config
only at start, and `docker compose up -d` alone does not restart them: the config is a mounted file, and Compose only
recreates a container whose own settings changed (1.1.5's pages said `docker compose up -d` here; fixed in 1.1.6).
Stop them first because the apply replaces the generated files (delete, then write), and a door restarting in that
moment finds its file missing. Since 1.1.7 such a door stops with "bind source path does not exist" and starts on its
next start; before 1.1.7, Docker put an empty root-owned directory where the file was, and the apply then failed.

```bash
docker compose stop door-admin door door-classifier door-gpu door-developer keydesk     # whichever you run
terraform -chdir=../clouds/vm apply -var settings_dir=/opt/settings-repo/settings
docker compose up -d                          # the doors (and the key desk, which reads its members at start)
```

When a team gains a model or a fallback, its existing keys do not have it: set `keys_follow_team: true` in the
catalogue, or rotate the keys ([models](models.md#failover)).

### 12. Upgrades and backups

- **Upgrades.** Back up first (below). Pull the new release's images: in `open/compose.yaml`, OneDoorAI's own images
  are pinned by version tag and the third-party images by digest, so a new release's Compose file names its images.
  Stop the doors, apply `clouds/vm` again, then `docker compose up -d` (the new image tags recreate the doors, so they
  read the new config) and the key step. LiteLLM's database schema is migrated by the admin service on start. From
  1.1.6 to 1.1.7 (measured live on 4 December 2026): about a minute, every key and usage record kept, and no database
  migration, as LiteLLM is unchanged.
- **While PostgreSQL is down** the doors keep answering (a database never fails a call), but the usage records of those
  calls are not written, and are not retried when it returns: the door logs `llm cost sink failed` and keeps the
  record's line in its own log. Plan database restarts for a quiet moment.
- **Back up**:
    - the PostgreSQL volume (`pg_dump` the `litellm` and `usage` databases);
    - `open/.env`, `open/secrets/` and `open/keys/` (a lost key store means new keys for every team);
    - the SeaweedFS volume, or use R2 with a bucket lock instead.
- **Check the images** before you run them: the door images are signed ([security](running.md#security)).

## Next

- [Settings](settings.md): teams, models, residency and what the VM refuses.
- [The open guardrail](guardrail.md) and [guardrail findings](guardrail-findings.md): the layers, and why these
  defaults.
- [Governed evaluation](../evaluation/index.md): the eval gate, the scorecard and the retirement re-test, the same on
  every edition.
