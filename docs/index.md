---
title: "One governed door for your teams' AI models"
description: "One governed door for your teams' AI models. A governed platform around LiteLLM, with governed evaluation through Inspect and a read-only dashboard."
hide:
  - toc
---

<div class="od-hero" markdown>

# One governed door for your teams' AI models

![Apps, agents and Inspect evaluations send every model call through OneDoorAI: the request is checked, LiteLLM routes it under the team's key, budget and limits, the model answers, the answer is checked before anyone sees it, and every call leaves a usage record; evaluation evidence is kept write-once.](assets/how-it-works.svg){ loading=lazy }

<p class="od-lede">OneDoorAI gives every team in an organisation one private address for calling language models. A
central team decides, in files that are reviewed like code, which teams may use which models, where the calls run and
who pays, what each team may spend, and what happens when a place is down. Every question and every answer is checked,
every call leaves a usage record, and new models are approved on evidence from <a href="https://inspect.aisi.org.uk/">Inspect</a> evaluations.</p>

[Quickstart](quickstart.md){ .md-button .md-button--primary }
[Concepts](concepts/index.md){ .md-button }
[GitHub](https://github.com/fluxorsoft/onedoorai){ .md-button }

</div>

<div class="od-shots">
<figure>
<a href="dashboard/#the-catalogue"><img src="assets/images/dashboard/catalogue.png" alt="The OneDoorAI dashboard's catalogue: each team's aliases and models with their cloud, status, evidence state, latest verdict, owner and region"></a>
<figcaption>The catalogue: which model serves which team, and on what evidence.</figcaption>
</figure>
<figure>
<a href="dashboard/#one-run"><img src="assets/images/dashboard/run.png" alt="One eval run in the dashboard: the model, judge, guardrail, keys, versions, settings commit, cost split, evidence location and each sample's score"></a>
<figcaption>One eval run: model, judge, versions, cost and every sample's score.</figcaption>
</figure>
<figure>
<a href="dashboard/#guardrails"><img src="assets/images/dashboard/guardrails.png" alt="The guardrail scorecard in the dashboard: attacks stopped and false refusals per team, their trend, and the refusals at the door"></a>
<figcaption>Guardrails: attacks stopped and false refusals per team.</figcaption>
</figure>
</div>

<p class="od-caption">The <a href="dashboard/">OneDoorAI dashboard</a>, with demo data. <a href="/demo/">Try the demo</a>: every page, made-up data, nothing to install.</p>

```bash
pip install onedoorai
```

## A governed platform around LiteLLM

OneDoorAI runs [LiteLLM](https://github.com/BerriAI/litellm), the open-source gateway, and builds the governance around
it: a request filter in front of it, a guardrail that reads everything or refuses the call, rules as files checked on
every pull request, keys written only to each team's own secret, a usage record per call that never holds the words,
and governed evaluation of models through [Inspect](https://inspect.aisi.org.uk/). It does not replace LiteLLM or
compete with it: it is the platform a central team puts around it.

OneDoorAI is not affiliated with BerriAI, Google or the UK AI Security Institute.

<div class="grid cards" markdown>

-   **One door for every team**

    ---

    One address, one request format (OpenAI's), one key per team. The key decides the team's models, the place they run,
    its budget and its limits. [Teams and keys](concepts/teams-and-keys.md)

-   **Rules as files**

    ---

    A model catalogue and one file per team. A plan that breaks a rule stops and lists every reason, before anything is
    deployed. [Rules as files](concepts/rules-as-files.md)

-   **Every word checked, or no call**

    ---

    Every message and every answer, streamed or whole, goes past a guardrail. When it cannot check all of it, the call is
    refused. [Guardrails](concepts/guardrails.md)

-   **Cost by team, without the words**

    ---

    One usage record per call: who, which model, where, tokens, cost and why it failed. Never the question or the
    answer. [Usage records](concepts/usage-records.md)

-   **Governed evaluation with Inspect**

    ---

    Models are tested with [Inspect](https://inspect.aisi.org.uk/), the open-source evaluation framework from the UK AI
    Security Institute, through the same door they will run through. They are approved for one evaluation configuration,
    on evidence stored write-once, through reviewed pull requests.
    [Governed evaluation](concepts/governed-evaluation.md)

-   **Runs on one VM too**

    ---

    The open edition runs on any Linux VM with Docker Compose, with no cloud project: the same settings and rules, an
    open-source guardrail on every question and answer, and write-once evidence in S3-compatible storage.
    [Open edition](open-edition/index.md)

-   **A read-only dashboard**

    ---

    The catalogue, every eval run, approvals, guardrails, quality per pound and retirements, in plain words, on any
    screen. It writes nothing. [The OneDoorAI dashboard](dashboard/index.md)

-   **Adapters, with honest levels**

    ---

    Providers, guardrails, identity, cost and evidence are adapters chosen by name. Each says how it was last proven.
    [Adapters and levels](concepts/adapters.md)

</div>

## Who it is for

- **Platform teams** who have been asked to give every team access to language models, and to keep it safe,
  affordable and dull.
- **Security and governance teams** who need to know that every question and answer is checked, that no app can go
  round the door, and that a model was approved on evidence.
- **Finance** who need cost by team, by person and by task, from records that hold no words.
- **App and agent teams** who want one address and a key, and nothing else to run.

## What is in the release

OneDoorAI 1.1.5 has two editions, from the same settings files and the same rules:

- **[Google Cloud](google-cloud/index.md)**: LiteLLM on Cloud Run in two regions behind one private address, Gemini on
  Vertex AI in each team's own project, Model Armor on every message and every answer, keys in Secret Manager, the
  usage record in BigQuery, and delivery by GitHub Actions with no stored passwords.
- **[Open](open-edition/index.md)** (new in 1.1.5): one Linux VM with Docker Compose and no cloud project. The door
  checks every question and answer with the open guardrail (a rule check and Presidio, plus a prompt-injection
  classifier when you choose it); models through the Gemini API and Ollama; usage records in PostgreSQL; evidence
  write-once in SeaweedFS or Cloudflare R2. What we measured to choose its defaults is public:
  [guardrail findings](open-edition/guardrail-findings.md).

The read-only [dashboard](dashboard/index.md) runs with either. [The contract](reference/contract.md) says what any
edition must provide.

You can try the door on your own machine first, with no cloud account and no cost:
[the quickstart](quickstart.md).

## Links

- Source code: [github.com/fluxorsoft/onedoorai](https://github.com/fluxorsoft/onedoorai) (Apache-2.0)
- Python package: [onedoorai on PyPI](https://pypi.org/project/onedoorai/)
- Releases: [what each release changed](releases.md)
- Help to plan, build or run it: [Fluxor Software](https://getpipewright.dev/), the makers of OneDoorAI
