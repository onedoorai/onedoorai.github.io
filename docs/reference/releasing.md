---
title: "How OneDoorAI is released"
description: "Built and tested in a private repository; only the release commit and its tag go to the public one, which alone publishes signed images with SBOMs to GHCR, the package to PyPI by trusted publishing, and the reusable workflows. CI, the live test, levels.yml and publish.yml."
---

# How OneDoorAI is released

OneDoorAI is built and tested in a private repository. Only the release commit and its tag go to the public
repository, [fluxorsoft/onedoorai](https://github.com/fluxorsoft/onedoorai), and only the public repository publishes:
the images to GHCR (signed, with an SBOM), the package to PyPI (trusted publishing, no token), and the reusable
workflows your onboarding repository calls at the tag. Nothing is called Certified without its own live pass for that
release.

![How a OneDoorAI release is made](../assets/images/14-releasing.png)

## In the private repository

1. **A release branch** (for 1.1.8, `aws-edition`): every change is a commit; patch versions only.
2. **CI on every push and pull request** (`ci.yml`), with no cloud access and pretend services. A newer push to the same
   branch replaces a run still going.
3. **The live test**, by hand, against real services: `python live/run.py --edition google|open`. It writes
   `live/results/<release>-<edition>.json`, each check marked `live` or `simulated`. Every finding is fixed on the
   branch.
4. **The levels**, by hand: `levels.yml` records the results files in the adapters' level files and opens a pull
   request.
5. **Review and merge**, then the release commit and its tag (`v1.1.8`) are pushed to the public repository only.

The publish workflow's jobs are guarded (`if: github.repository == 'fluxorsoft/onedoorai'`), so the private
repository never publishes.

### What CI runs

| Job | What it runs |
|---|---|
| `checks` | the request filter; the key step, the evidence and every adapter's conformance (pretend services); the package builds, installs and runs; the Inspect plug-in, the eval gate, the scorecard, the re-test, the onboarding template and the dashboard; Terraform format, validation and the platform planned with every switch off and on; the settings' rules; the open edition's files from the settings |
| `gateway` | the real gateway image with pretend providers: every message and answer checked, safety rules per team, agents by Google identity and by OIDC, the published-keys job, vLLM rows checked by Model Armor, a custom CA bundle, the usage record on a 429, the developers' door, the runner with the eval gate, the dashboard image |
| `open-door` | the open edition's door as it ships: the real LiteLLM, the rule check and Presidio, pretend models; the layers in order, the developers' door, a pretend vLLM, agents by OIDC and the key desk |
| `classifier-images` | `door-classifier` and `door-gpu` built as they ship (not pushed) when an input listed in `.github/classifier-paths.txt` changes, and always on `release-*` branches |

### The levels (`levels.yml`)

Started by hand after the live test, with the results files the live run wrote (never written by hand). It runs
`scripts/levels.py record` for each file (all files must be for the same release; only live passes are taken), writes
the README's adapter table from the level files (`levels.py table`), checks the release (`levels.py check`; since 1.1.7, without `--release` it checks for the package's own version,
as the publish step does, so the two cannot disagree), and opens
a pull request with the level files and the README. [Adapters and levels](../concepts/adapters.md#levels) says what each
level means.

## In the public repository: `publish.yml`

On a `v*` tag, with no cloud access:

| Job | What it does |
|---|---|
| `publish` | verifies LiteLLM's image signature, builds `gateway`, `runner`, `app`, `dashboard`, `door`, `door-classifier` and `runner-open`; checks the gateway and door images hold no part of LiteLLM's `enterprise` folder and no Llama-licensed model; pushes them to GHCR, tags them with the version and signs them (cosign, keyless); makes an SPDX SBOM for each and attaches it as a signed attestation; the gateway and door images' SBOMs must list PyJWT and cryptography |
| `publish-gpu` | the same for `door-gpu`, on a runner of its own for disk room (CUDA). Built and published, not tested live on a GPU |
| `package` | with no publishing rights: the tag and the package's version agree; nothing is called Certified without a live pass for this release (`levels.py check`); the package built and checked (`twine check --strict`); its SBOM with the release's pinned dependencies (`requirements/cli.txt`) |
| `pypi` | after all three: the package to PyPI by trusted publishing, from the `pypi` environment, with no token |

## What you get

- Signed images at `ghcr.io/fluxorsoft/onedoorai/<image>:1.1.8`, each with an attested SBOM
  ([images](package.md#container-images)).
- `pip install onedoorai==1.1.8` ([the package](package.md)).
- The reusable workflows `deploy.yml@v1.1.8`, `deploy-aws.yml@v1.1.8` and `gate.yml@v1.1.8`, which onboarding repositories call
  ([workflows: how they run](../google-cloud/workflows.md)).

Verify an image with cosign 3 or newer:

```bash
cosign verify ghcr.io/fluxorsoft/onedoorai/gateway:1.1.8 \
  --certificate-identity-regexp '^https://github.com/fluxorsoft/onedoorai/' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

## Measured for 1.1.8

Four live runs of the AWS edition in Europe (Stockholm), on 16 and 17 December 2026, each torn down after: every
feature of the edition, including failover, the database copy, the upgrade lane and the deploy workflow
([what was tested](../aws/security.md#tested-live-on-aws)). The live suite's AWS run made `bedrock`,
`bedrock-guardrails`, `aws-secrets-manager`, `s3` and `postgres` Certified for 1.1.8. Every other adapter is Certified for
1.1.8 by carrying forward its last live pass, because its code has not changed since (`levels.py carry`); a changed
adapter would fail the check until it passed live again. `secret-manager` stays Community.

## Measured for 1.1.7

The live test ran the open edition on one VM: the route of a new install on 1.1.6, the upgrade to 1.1.7 in place (about
a minute, no database migration), then `live/run.py`. Eleven open edition adapters are Certified for 1.1.7; the Google
Cloud adapters were not live-tested for 1.1.7 and stay Tested (1.1.6); the key store `secret-manager` stays Community
([the levels in 1.1.7](../concepts/adapters.md#the-levels-in-118)).

## Measured for 1.1.6

About 40 minutes of Actions a push on a release branch, 21 of them for the two classifier images. The live test ran
the open edition on one VM and the Google Cloud edition upgraded from v1.1.5 in trial projects. Every adapter is
Certified for 1.1.6 except `gemini` (Tested at 1.1.5: Google answered 503 all morning) and the key store
`secret-manager` (Community) ([the levels in 1.1.6](../concepts/adapters.md#the-levels-in-116)).
