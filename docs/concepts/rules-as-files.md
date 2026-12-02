---
title: "Rules as files"
description: "A model catalogue and one file per team, checked against every rule on every pull request."
---

# Rules as files

What the door allows is written in files, kept in Git and changed by pull request. There is no console to click: the
admin UI is for looking, and the daily drift check finds and reverts changes made by hand.

![Configure: from files to the door](../assets/images/3-configure.png)

## The catalogue

`settings/catalogue.yaml` is written by the central team, with security. It lists the approved models, where each may
run, the residency rules and which teams may leave the default, and the limits no team may exceed:

```yaml
models:
  gemini-3.5-flash:
    locations: [eu, global]
    review_by: "2027-02-01"     # the plan fails after this date: check the model's retirement, then move it
    timeout_seconds: 45         # then the next location is tried, and this one rests for two minutes

residency:
  eu:                           # the default: model calls stay in the eu location
    locations: [eu]
  eu-then-global:
    locations: [eu, global]
    approved_teams: [support]   # leaving the default needs the team's name here

limits:
  max_monthly_usd: 100          # no team may ask for more
  max_key_days: 90
```

The catalogue also holds the named safety rule sets, the coding tools of the developers' door, tool servers, provider
tools a team may ask for, and, from settings schema 3, governed evaluation and the adapters. [Settings](../reference/settings.md)
lists every field.

## A team file

`settings/teams/<team>.yaml`, one per team. The central team writes it from the team's request; the team's owner
approves it:

```yaml
owner: support-leads@example.com
project: support-project-id     # where its model calls run and are billed
residency: eu-then-global       # in the catalogue; needs the team's name there
models:
  chat:                         # the app calls it support-chat
    model: gemini-3.5-flash
    locations: [eu, global]     # tried in this order
budget_monthly_usd: 10
limits: {rpm: 60, tpm: 100000}
keys: [1]
key_days: 30
app_service_account: llm-app    # made for the team; the only reader of its key
network: {region: europe-west1, cidr: 10.71.0.0/24}   # leave out when the project already reaches the gateway
```

To remove a team, delete its file: its grant, key, secret and network go.

## The plan stops, and lists every reason

Every pull request runs a plan that checks the settings against every rule, offline. It stops, and lists every reason,
when:

- the model is not in the catalogue, or is past its review date;
- a place is not offered, or is outside the team's residency;
- the residency is not approved for the team;
- a project is used by two teams;
- the budget, limits or key life are missing or too high;
- a governed evaluation rule is broken (a candidate model given to a team, a judge that could grade itself, an approval
  with no evidence).

## Settings versions

`settings/catalogue.yaml` may say `schema: N`. The gateway refuses settings newer than it reads, and names the version
it needs. Every field added since schema 1 has a default equal to the older behaviour, so older settings keep planning
unchanged. Schema 3, from 1.1.3, adds governed evaluation and named adapters.

## Where the settings live

The gateway's code and an organisation's settings live apart. An organisation makes a private **onboarding
repository** that pins a release, holds the catalogue, the platform's settings and the team files, and runs the plan
on every pull request ([the onboarding repository](../google-cloud/onboarding.md)).
