---
title: "Data, security and cost"
description: "Where the OneDoorAI dashboard's data comes from, what it may read, how it is kept safe, and what it costs on Google Cloud."
---

# Data, security and cost

## Where its data comes from

| Source | Read with | Google Cloud edition | Elsewhere |
|---|---|---|---|
| Settings (catalogue, team files, evidence summaries) | files | baked into the image at deploy time | a mounted folder |
| Their history in Git | `git log` and `git show` only, or a history file | a history file baked in at deploy time | a mounted clone or mirror |
| Evidence (evidence JSON, `.eval` logs) | the evidence store's `list` and `get` | `gcs` | `files`, or `s3` (the open edition) |
| Usage records | the cost sink's `query`, and its `aggregate` when it has one | `bigquery` | `postgres` |
| Adapter levels | files | baked in | baked in |

Evidence is write-once, so evidence JSON and `.eval` headers are kept in memory once read; listings, the settings and
usage records are kept for 60 seconds. Usage records are read for the last 90 days (`DASHBOARD_DAYS`); the sample page
reads two days around its run. The guardrails and quality pages ask the cost sink for sums (refusals by team and
filter; the cost of the runs shown), so their answer stays small with a million records. A cost sink without sums is
read record by record and added up by the dashboard, with the same results. Evidence is read 64 documents at a time
(since 1.1.5; `DASHBOARD_READERS`).

## Security

- **Read-only.** Every route is a `GET`. The app reaches the evidence store through `list` and `get`, and the cost sink
  through `query` and `aggregate`, which only read. On Google Cloud it holds no key. On the open edition it holds its
  own evidence key, which may only read and list, and a database role that may only read (since 1.1.5). Tests prove
  both.
- **Words.** Usage records hold none. `.eval` logs hold the suites' samples, which are synthetic or approved data by
  rule; a sample's input, target and answer are shown on the sample page only. Everything shown is escaped.
- **Headers.** A content security policy (scripts from the dashboard only, no inline script), `X-Frame-Options: DENY`,
  `nosniff`, no referrer and no caching of pages. The pages load nothing from the internet: the fonts and scripts are
  in the package.
- **Logs.** Access lines name the path, never a token or a header's value.
- **Usage queries.** Every query carries a byte cap (`max_bytes`, 10 GiB by default): a bigger query is refused and
  bills nothing, and the page says the usage could not be read.

Three choices on Google Cloud, accepted for 1.1.4:

- **Its own way out to the internet.** The dashboard has no VPC connector, so it reaches Cloud Storage, BigQuery and
  IAP's public signing keys directly, unlike the gateway (whose network has no internet route). It needs that route to
  check IAP's signed header on every request. It is safe because the service holds no keys or secrets of any kind, only
  reads, and accepts requests only from the internal load balancer.
- **Settings baked in at deploy time.** The settings and their Git history are copied into the image when the deploy
  workflow builds it, and rebuilt on every settings change. It shows the settings as last deployed (what the gateway
  serves) and needs no deploy key, no clone and no access to GitHub.
- **Partitions and a byte cap, no clustering.** The usage table is partitioned by day and every query carries the byte
  cap. It is not clustered on `task` (the log sink's table cannot be).

## What it costs on Google Cloud

List prices, in US dollars, as published by Google in November 2026; figures marked *estimate* are worked out, not
quoted.

| Item | Cost |
|---|---|
| Cloud Run service, minimum 0 instances (`dashboard.min_instances`, since 1.1.5), billed only while answering | $0.000024 per vCPU-second, $0.0000025 per GiB-second, $0.40 per million requests; free each month per billing account: 180,000 vCPU-seconds, 360,000 GiB-seconds, 2 million requests (Tier 1 regions; London is Tier 2, with higher rates). *Estimate:* 2,000 page views a month is about 1,000 vCPU-seconds and 2,000 GiB-seconds: inside the free tier; without it, under $0.10 a month |
| Identity-Aware Proxy | no charge for IAP on Google Cloud resources |
| Load balancer and DNS | the existing internal load balancer: a backend service and a host rule, no new forwarding rule. One private DNS zone (*estimate:* $0.20 a month) |
| BigQuery queries | on-demand $6.25 per TiB scanned, the first 1 TiB each month free. *Estimate:* 1 million records in the 90-day window are about 0.5 GB: about $0.003 a page that reads them all. The cap bounds any one query at $0.06 |
| Cloud Storage reads | *estimate:* well under $0.01 a month; evidence is kept in memory once read |
| The image in Artifact Registry | *estimate:* about 0.6 GB at $0.10 per GB a month: about $0.06 a month |

Always on (`dashboard.min_instances: 1`, since 1.1.5, off by default): one instance runs all the time, so no first
request waits for one to start (its CPU is still given only while it answers, so its first page still reads the
evidence: see [the first request](running.md#the-first-request-to-a-fresh-instance)). *Estimate:* about US$50 a month
for 1 vCPU and 512 MiB in a Tier 1 region with instance-based rates; the dashboard's default 2 GiB costs more. Check
Cloud Run's current prices for your region.

In Compose and on the [open edition](../open-edition/dashboard.md), the dashboard and PostgreSQL cost nothing beyond the machine they run on.

## Built for more than one cloud

The pages are written for any cloud, so another edition changes data, not templates. Labels say provider, region,
evidence store, cost records and identity; a product name appears only as data (an adapter's name, a model's name, a
storage address). Every cloud and provider gets one neutral chip, with no brand colours or logos, and money is in US
dollars with a local currency beside it at a rate you choose.
