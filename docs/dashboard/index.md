---
title: "The OneDoorAI dashboard"
description: "A read-only web view of governed evaluation: the catalogue, every eval run, approvals, guardrails, quality per pound, retirements and adapters."
---

# The OneDoorAI dashboard

A read-only web view of governed evaluation: which models serve which teams and on what evidence, every eval run, the
approvals and who made them, how the guardrails perform, what quality costs, which models are leaving, and one
sample's calls through the door. New in 1.1.4, off by default.

It writes nothing. Approvals are pull requests, and the settings, the evidence store and the cost sink are only read.
Every page has plain-words help, works on a phone, and is written for any cloud.

The pictures below use demo data (synthetic: example.com people, an example bucket).

!!! tip "Try the demo"
    [Open the demo dashboard](../demo/index.html): the released dashboard, saved page by page with made-up data. Click
    through the catalogue, the eval runs, one run's samples, the guardrail scorecard and Inspect View, with nothing to
    install. In the demo, the runs filter offers saved choices only; your own dashboard reads your store live.

## The catalogue

Every alias (a team's name for a model) the settings serve: its catalogue model, the cloud, its status, its evidence
state, the latest verdict, the owner, the region and any deadline; then every catalogue model with its suites,
locations, review date and replacement.

![The catalogue page: a table of each team's aliases and models with their cloud, coloured status and state badges, latest verdict, owner and region, and below it the catalogue models](../assets/images/dashboard/catalogue.png)

## Eval runs

Every gate run, newest first: the tasks, the scores against their thresholds, the number of samples, the cost, how long
it took, and the `.eval` file with a link to Inspect View. Filter by subject (a model or a team model), status or
cloud.

![The eval runs page with its filter and a table of runs; an error run's scores are shown in grey](../assets/images/dashboard/runs.png)

## One run

The model, the judge, the guardrail, the keys used, the versions, the settings commit, the cost split between the model
and the judge, where the evidence is stored, and each sample's score.

![One eval run's details and its samples, each scored "correct (C)"](../assets/images/dashboard/run.png)

## One sample

A sample's question, target and answer, joined by its task id to its calls through the door: the key, the model, the
tokens, the cost, the seconds and the guardrail's verdict for each call.

![One sample's words and the usage records of its two calls](../assets/images/dashboard/sample.png)

## Approvals

What is waiting (candidates and models waiting for evidence), what is approved and on which evidence summary, and the
history in Git: status changes, team model moves and summaries added, each with its pull request and author.

![The approvals page: a waiting candidate, the approving summary and the pull request history](../assets/images/dashboard/approvals.png)

## Guardrails

Per team: attacks stopped and false refusals from the guardrail scorecard's runs, with their trend; and the refusals at
the door by filter, from the usage records.

On the [open edition](../open-edition/dashboard.md) (since 1.1.5), every usage record says whether the door checked
prompt injection. The page counts, per team, the calls that went through a door with its classifier off, and marks the
team in amber: **prompt injection not checked**.

![The guardrail scorecard: one card per team with attacks stopped, false refusals, a trend line and the refusals at the door](../assets/images/dashboard/guardrails.png)

## Quality per pound

Each model's newest verdict: its score, and the cost per 1,000 samples as Inspect counted it and as the gateway
recorded the same calls, in US dollars with pounds beside them at a rate you choose.

![The quality per pound table with dollars and pounds](../assets/images/dashboard/quality.png)

## Retirement watch and adapters

The retirement watch lists models near their review date, retiring, or with a replacement named, with the
replacement's state and each team's re-test verdict. The adapters page shows each adapter by kind, with its cloud, its
level and its last live pass.

![Adapter cards per kind with cloud chips and certified levels](../assets/images/dashboard/adapters.png)

## Help

`/help` explains everything in plain words for a reader with no AI background: what OneDoorAI is, the words used, how a
model gets approved (six steps, from proposed to retired), how to read each page, the questions people ask, and who to
ask. Every page links its own section from the `?` by its title.

![The help page's six numbered steps from proposed to retired](../assets/images/dashboard/help.png)

## On a phone

From a 320 px phone to a 2,560 px screen. On a phone the pages fold into a menu button, and the catalogue and the runs
become one card per row.

<div class="od-phones" markdown>

![The eval runs on a phone, one card per run](../assets/images/dashboard/phone-runs.png){ width="280" }
![The phone menu open, listing every page](../assets/images/dashboard/phone-menu.png){ width="280" }

</div>

## A JSON API

Every page has a JSON twin under `/api/` (`/api/catalogue`, `/api/runs`, `/api/approvals`, `/api/guardrails`,
`/api/quality-per-pound`, `/api/retirements`, `/api/adapters` and the rest), behind the same sign-in. Every page and
every answer is a `GET`. [The contract](../reference/contract.md#10-the-dashboards-api) lists them.

## Next

- [Sign-in and running it](running.md): on your machine, in Compose, and on Google Cloud.
- [Data, security and cost](security.md): where its data comes from, what it may read, and what it costs.
