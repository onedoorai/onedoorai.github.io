---
title: "A governed LLM gateway and eval gate"
description: "OneDoorAI: a governed LLM gateway and eval gate, built on LiteLLM and Inspect, that runs anywhere: on Google Cloud, on AWS or on any Linux machine with Docker. One governed door for your teams' AI models."
hide:
  - toc
---

<div class="od-hero" markdown>

# A governed LLM gateway and eval gate that runs anywhere

![Apps, agents and Inspect evaluations send every model call through OneDoorAI: the request is checked, LiteLLM routes it under the team's key, budget and limits, the model answers, the answer is checked before anyone sees it, and every call leaves a usage record; evaluation evidence is kept write-once.](assets/how-it-works.svg){ loading=lazy }

<p class="od-lede">One governed door for your teams' AI models, built on <a href="https://github.com/BerriAI/litellm">LiteLLM</a>
and <a href="https://inspect.aisi.org.uk/">Inspect</a>, on Google Cloud, AWS or any Linux machine with Docker. OneDoorAI gives
every team in an organisation one private address for calling language models. A central team decides, in files that are reviewed like code, which teams may use which models, where the calls run and
who pays, what each team may spend, and what happens when a place is down. Every question and every answer is checked,
every call leaves a usage record, and new models pass an eval gate: they are approved on evidence from Inspect
evaluations, stored write-once.</p>

[Quickstart](quickstart.md){ .md-button .md-button--primary }
[Install on any Linux machine](open-edition/install.md){ .md-button }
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

## A gateway and an eval gate, built on LiteLLM and Inspect

OneDoorAI is two things a central team needs, built on two open-source engines:

- **A governed LLM gateway.** It runs [LiteLLM](https://github.com/BerriAI/litellm), the open-source gateway, and builds
  the governance around it: a request filter in front of it, a guardrail that reads everything or refuses the call,
  rules as files checked on every pull request, keys written only to each team's own key store, and a usage record per
  call that never holds the words.
- **An eval gate.** It runs [Inspect](https://inspect.aisi.org.uk/), the open-source evaluation framework, through the
  same door: the gate that approves a model on evidence stored write-once, the guardrail scorecard, and the re-test when
  a model retires.

It does not replace LiteLLM or Inspect: it is the platform a central team puts around them. It runs on Google Cloud, on AWS,
or on any Linux machine with Docker: a VM in any cloud, servers on your own premises, a workstation.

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

-   **Every message checked, or no call**

    ---

    Every message and every answer, streamed or whole, goes past a guardrail. When it cannot check all of it, the call is
    refused. On Google Cloud that is Model Armor. On the open edition the rule check and Presidio always run; the
    prompt-injection classifier runs only when you choose it (off by default on machines without a GPU).
    [Guardrails](concepts/guardrails.md)

-   **Cost by team, without the words**

    ---

    One usage record per call: who, which model, where, tokens, cost and why it failed. Never the question or the
    answer. [Usage records](concepts/usage-records.md)

-   **An eval gate with Inspect**

    ---

    Models are tested with [Inspect](https://inspect.aisi.org.uk/), the open-source evaluation framework from the UK AI
    Security Institute, through the same door they will run through. They are approved for one evaluation configuration,
    on evidence stored write-once, through reviewed pull requests.
    [Governed evaluation](concepts/governed-evaluation.md)

-   **Runs anywhere**

    ---

    The same settings and rules on Google Cloud, on AWS with Amazon Bedrock, or on any Linux machine with Docker
    Compose and no cloud project, with a guardrail on every question and answer and write-once evidence.
    [The AWS edition](aws/index.md) · [Install anywhere](open-edition/install.md)

-   **Agents and people, by OIDC**

    ---

    Agents sign in with their own OIDC identity and get their own key, models and budget. People get their own key
    from the key desk by signing in. Nothing is inferred, and nothing falls back. [Identity](concepts/identity.md)

-   **A read-only dashboard**

    ---

    The catalogue, every eval run, approvals, guardrails, quality per pound and retirements, in plain words, on any
    screen. It writes nothing. [The OneDoorAI dashboard](dashboard/index.md)

-   **Adapters, with honest levels**

    ---

    Providers, guardrails, identity, cost, evidence and key stores are adapters chosen by name. Each says how it was
    last proven.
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

OneDoorAI has three editions, from the same settings files and the same rules. Google Cloud and AWS have the same
features, each on its own cloud's services; the open edition runs anywhere else:

- **[Google Cloud](google-cloud/index.md)**: LiteLLM on Cloud Run in two regions behind one private address, Gemini on
  Vertex AI in each team's own project, Model Armor on every message and every answer, keys in Secret Manager, the
  usage record in BigQuery, the dashboard behind Identity-Aware Proxy, and delivery by GitHub Actions with no stored
  passwords.
- **[AWS](aws/index.md)** (new in 1.1.8): LiteLLM on ECS Fargate in two zones behind one private HTTPS address, Amazon
  Bedrock models through the door's own role with no key anywhere, the open guardrail with Amazon Bedrock Guardrails
  when you choose it, keys in Secrets Manager, usage records and cost reports in PostgreSQL, write-once evidence and
  admin records in S3 with Object Lock, no internet route, agents, the key desk and the developers' door, your own KMS
  keys, a second region with failover, the dashboard behind your own identity provider, and delivery by GitHub Actions
  with no stored keys. It was tested live in Europe (Stockholm) end to end ([security and testing](aws/security.md)).
- **[Open](open-edition/index.md)** (new in 1.1.5): any Linux machine with Docker Compose, and no cloud project: a VM
  in any cloud, an on-premises or bare-metal server, a workstation, or a machine with an NVIDIA GPU. The door
  checks every question and answer with the open guardrail (a rule check and Presidio, plus a prompt-injection
  classifier when you choose it); models through the Gemini API and Ollama; usage records in PostgreSQL; evidence
  write-once in SeaweedFS or Cloudflare R2. It was tested live on a cloud Linux VM (4 vCPU, 16 GB, no GPU).
  What we measured to choose its defaults is public: [guardrail findings](open-edition/guardrail-findings.md).
  [Install it](open-edition/install.md), step by step.

New in 1.1.6, on both editions and off unless chosen: **agents sign in with their own OIDC identity** (Keycloak
Certified; Entra ID, Okta and Auth0 Community), and **people get their own key from the key desk** by signing in with
`onedoorai login`, never seeing a shared key ([identity: agents and people](concepts/identity.md)). Your own vLLM can sit
behind the door too ([your own vLLM](open-edition/own-models.md)), and every usage record says where its cost came from.

1.1.8 adds the AWS edition and makes every adapter Certified (except the Google Secret Manager key store): the AWS ones
by a live run on AWS, the others because their code is unchanged since their last live pass ([releases](releases.md)).

The read-only [dashboard](dashboard/index.md) runs with all three editions. [The contract](reference/contract.md) says what any
edition must provide.

You can try the door on your own machine first, with no cloud account and no cost:
[the quickstart](quickstart.md).

## Links

- Source code: [github.com/fluxorsoft/onedoorai](https://github.com/fluxorsoft/onedoorai) (Apache-2.0)
- Python package: [onedoorai on PyPI](https://pypi.org/project/onedoorai/)
- Releases: [what each release changed](releases.md)

## Contact

<div class="od-contact" markdown>
**Get in touch:** [**hello@getpipewright.dev**](mailto:hello@getpipewright.dev)
</div>
