---
title: "Get started with the open edition"
description: "The open edition in short, on any Linux machine with Docker: setup.sh, the settings apply, Compose, allowing links, and the first teams and keys."
---

# Get started

The short version. For the differences between a cloud VM, your own servers, a workstation and a GPU machine, and
every step with its checks, see [install anywhere](install.md).

## Before you start

- **A Linux machine** (a VM or a server) with Docker Engine and the Compose plugin, Terraform 1.11 or later, and Git. Size:
    - the standard door with Ollama and a small model: 4 vCPU and 16 GB of memory;
    - the classifier on the CPU: about 3 GB more memory, and seconds per call;
    - disk: 30 GB, or 40 GB with the classifier image.
- **A settings repository**, a copy of `settings/open-example`. Every team says `cloud: vm`, and the catalogue chooses
  the open adapters ([settings](settings.md)):

    ```yaml
    schema: 3
    adapters: {guardrail: rules, cost_sink: postgres, evidence_store: s3, key_store: files}
    ```

- **For Gemini**: a Gemini API key on a **paid tier**. On the free tier, Google may use what is sent to improve its
  products, so never send real data with a free key ([models](models.md)).
- **For the dashboard**: an OIDC client (any OIDC provider) and a DNS name with TLS in front of port 4002
  ([the dashboard](dashboard.md)).

## Set it up

```bash
git clone --branch v1.1.6 https://github.com/fluxorsoft/onedoorai /opt/onedoorai && cd /opt/onedoorai/open
sudo ./setup.sh                                   # .env, secrets/ and keys/ with random values, never printed
# the Gemini API key into the key store: see "The key store", the platform's own keys
# in .env: ONEDOORAI_REPO=/opt/settings-repo and ONEDOORAI_SETTINGS=settings (your settings repository and its folder)
terraform -chdir=../clouds/vm init && terraform -chdir=../clouds/vm apply -var settings_dir=/opt/settings-repo/settings
docker compose up -d                              # PostgreSQL, SeaweedFS, the admin service, the door, Ollama
docker compose exec ollama ollama pull qwen3:0.6b && docker compose exec ollama ollama cp qwen3:0.6b qwen3-0.6b
```

`setup.sh` makes what the Compose file needs, once, and never overwrites:

- `open/.env` (0600): the profiles (`COMPOSE_PROFILES=standard,ollama`), LiteLLM's master and salt keys, the database
  password and the evidence bucket's name;
- `open/secrets/` (0700; its files 0644 inside the closed folder, as each is mounted into a container that runs as its
  own user): the usage records' writer and reader passwords and connection strings, and two evidence keys for
  SeaweedFS (`secrets/seaweedfs-s3.json`): the runner's (`evidence-access-key`, `evidence-secret-key`: Read, Write,
  List, Admin) and the dashboard's own (`dashboard-evidence-access-key`, `dashboard-evidence-secret-key`: Read and List
  only);
- `open/keys/` (0700, owned by the containers' user 65532): the [key store](key-store.md).

The Gemini API key goes into the key store as [the platform's own key](key-store.md#the-platforms-own-keys).

Then:

1. Make the evidence bucket with Object Lock, and check that it is write-once ([evidence](evidence.md)).
2. Make the teams and keys (next section).
3. Call the door at `http://127.0.0.1:4001/v1` with a team's key, the same way as on any edition
   ([the contract](../reference/contract.md)).

## Allow the hosts links may name

!!! warning "A new install refuses every link until you allow its host"
    The rule check refuses every link, in questions and in answers, whose host is not in `URL_ALLOW`, and `URL_ALLOW`
    is empty on a new install. So at first every link is refused:
    `Content blocked by rules (rules: link_not_allowed)`.

Add the hosts your teams may name to `open/.env`, comma-separated and exact (`docs.example.com` does not allow
`www.example.com`), then start the door again:

```bash
echo 'URL_ALLOW=docs.example.com,www.example.com' | sudo tee -a .env > /dev/null
docker compose up -d                              # the door starts again with the new list
```

## Teams and keys

```bash
docker compose run --rm runner keys --teams /srv/generated/runner/teams.json --wanted /srv/generated/runner/wanted.json            # what would change (exit 2)
docker compose run --rm runner keys --teams /srv/generated/runner/teams.json --wanted /srv/generated/runner/wanted.json --apply    # make it so
```

- The teams are made or updated in LiteLLM with their models, monthly budget and limits: the same fields Terraform sets
  on Google Cloud.
- A team that is not in the settings is reported, never deleted.
- Keys are made, kept, rotated and deleted as the settings say. Their values are written only to the files key store
  ([the key store](key-store.md)).

After a settings change: `terraform -chdir=clouds/vm apply`, then restart the doors so they read the new config, then
the key step. `docker compose up -d` alone does not restart them: the config is a mounted file, and Compose only
recreates a container whose own settings changed (1.1.5's pages said `docker compose up -d` here; fixed in 1.1.6):

```bash
docker compose restart door-admin door        # and door-classifier, door-gpu or door-developer, whichever you run
docker compose restart keydesk                # if you run the key desk: it reads its members at start
```

The daily jobs (keys, budgets, the admin record), the eval gate and the example systemd timer are on
[running it](running.md).
