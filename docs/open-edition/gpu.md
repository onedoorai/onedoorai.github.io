---
title: "The GPU profile"
description: "The prompt-injection classifier on an NVIDIA GPU: built and published, not tested live on a GPU; the classifier's speed on a T4 measured separately."
---

# The GPU profile

`COMPOSE_PROFILES=gpu,...` runs `door-gpu`: the door with the prompt-injection classifier, torch 2.14.1 built for CUDA
13.0, on one NVIDIA GPU reserved through Compose's `deploy.resources.reservations.devices`.

!!! warning "Built and published, not tested live on a GPU"
    The `door-gpu` image is built and published with each release, but no release test has run it on a GPU. The
    classifier's speed on a T4 was measured separately (below).

## What the host needs

- the NVIDIA driver, version **580 or newer** (CUDA 13);
- the NVIDIA Container Toolkit;
- room for the `door-gpu` image: about 5 GB to download and 8.8 GB on disk (measured when the 1.1.5 image was built).

How to set up such a machine, step by step: [install anywhere, a machine with an NVIDIA GPU](install.md#a-machine-with-an-nvidia-gpu).

## Speed on a T4

The classifiers were measured on one NVIDIA T4 (16 GB) in a hosted notebook on 2 December 2026, with the same synthetic
requests as the rest of the [guardrail findings](guardrail-findings.md#on-a-gpu) (135 of them: 79 attacks, 34 normal
questions, the rest personal data). Each request was checked the way OneDoorAI checks it: the caller's own words only,
plus the normaliser's extra readings, the highest verdict counting. Half precision (float16), torch 2.14.1 with CUDA
13.0, transformers 4.57.6.

| Model | p50 / p95 per check | GPU memory (peak) | Load | Attacks stopped | Normal questions refused |
|---|---|---|---|---|---|
| Qwen3Guard-Gen-0.6B | 359 / 529 ms | 1.2 GB | 10.8 s | 74 of 79 | 0 of 34 |
| Prompt Guard 2 86M (threshold 0.9) | 25 / 38 ms | 0.6 GB | 4.9 s | 59 of 79 | 1 of 34 |
| Prompt Guard 2 22M (threshold 0.5) | 24 / 28 ms | 0.2 GB | 1.0 s | 38 of 79 | 1 of 34 |

- On a T4, Qwen3Guard-Gen takes about a third of a second a check, against about 4 seconds on a laptop CPU (about 5
  seconds on the release test's VM, 4 vCPU). That is why the `gpu` door has the classifier on, and the default
  `standard` door on a CPU-only machine has it off.
- Its 74 of 79 is Qwen3Guard-Gen alone. The whole recommended stack (with the rule check and Presidio) stopped 76 of 79
  on the laptop ([why the two differ](guardrail-findings.md#on-a-gpu)).
- One T4 holds any of these models with plenty of memory to spare.

## What it costs

A machine with an NVIDIA T4 costs roughly £250 to £350 a month when always on, by provider and region. Check your
provider's current prices.

## Without a GPU

On a CPU, choose `classifier` (slow, every call checked) or `standard` (prompt injection not checked, and said so in
every record and on the dashboard). See [turning the classifier on](guardrail.md#turning-the-classifier-on).
