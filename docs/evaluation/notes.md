---
title: "Notes"
description: "Refusals in an evaluation, free-tier limits, and Model Armor notes."
---

# Notes for evaluators

## Refusals in an evaluation

A call the guardrail refuses is a 400 whose message names the guardrail and the filters that matched, for example
`Content blocked by Model Armor (modelarmor: sdp, pi_and_jailbreak)` ([the contract](../reference/contract.md#3-the-safety-rule)).
Inspect reports it as a refusal (`stop_reason: content_filter`), not an error, and keeps the message, so a scorer can count
refusals by filter. A scorer for attacks should read `stop_reason`: a model's answer that only sounds like a refusal ("I'm
sorry to hear...") is not one.

## Free tiers: the candidate and the judge share limits

On a free tier (the Gemini API free tier, for example) the per-minute limit belongs to the provider's model. When the model
under test and the judge are the same provider model, they share it, and many calls come back 429 (each one is in the
usage record, `ok: false`, `error_code: "429"`). Give the judge a different model, or use a paid key, and keep
`--max-connections` low (4, say). Free tiers may also let the provider use what is sent: evaluate with synthetic data only.

## A judge on a CPU

On the open edition the judge can be a small local model on the machine's processor (Ollama, a vLLM CPU image). It is
slow, and the defaults are set for hosted models:

- **One connection.** The gate sends 4 samples at once by default (`--max-connections`, or `GATE_MAX_CONNECTIONS`). A
  CPU judge answers one at a time, so the others wait, time out (408), and the router then refuses with 429: the run
  stalls. Run the gate with `--max-connections 1`.
- **Short judge instructions.** A model that reasons at length before it grades (Qwen3, for example) can spend
  thousands of tokens on each sample. Give the scorer short instructions, `model_graded_fact(instructions=JUDGE)`, that
  end with the model's switch for no reasoning where it has one (`/no_think` for Qwen3).
- **Expect minutes a sample.** Measured on 8 CPU cores with a 1.7B candidate and a 1.7B judge: about 20 minutes for a
  five-sample suite. Use a hosted judge, or a GPU, for anything bigger.

## Model Armor notes

- **Capabilities differ by region.** A template that asks for a filter the region does not offer is refused when it is
  made. For example, the malicious URI filter is not offered in `europe-west2` (`Region 'europe-west2' does not support the
  requested capabilities: 'Malicious URI filter'`); `europe-west1` has it. Check the regions you use before choosing filters.
- **Basic sensitive data protection** (`sdp`) finds card numbers and similar, but not UK bank details: a sort code and
  account number pass it. For those, use an advanced template with a Sensitive Data Protection inspect template that has
  a custom info type for them.
- **The regional endpoint.** Model Armor is served per region, and `gcloud model-armor` needs the region's endpoint; without
  it, listing templates says `PERMISSION_DENIED`:

  ```bash
  export CLOUDSDK_API_ENDPOINT_OVERRIDES_MODELARMOR=https://modelarmor.europe-west1.rep.googleapis.com/
  gcloud model-armor templates list --location=europe-west1 --project=your-project-id
  ```
