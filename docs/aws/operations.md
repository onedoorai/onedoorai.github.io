---
title: "Running OneDoorAI on AWS"
description: "Jobs and alarms, a second region with Route 53 failover, promoting and returning the database copy, and the upgrade lane for new LiteLLM releases in the AWS edition of OneDoorAI."
---

# Running it on AWS

## Jobs on a schedule

EventBridge Scheduler starts the runner as an ECS task, inside your network:

| Job | When | What it does |
|---|---|---|
| Drift check (`drift_check`) | daily, 06:00 UTC | plans LiteLLM and the keys against the settings, and fails when they differ |
| Budget levels (`budget_alerts`) | hourly | a log line per team; the alarm at 80% of a team's budget is built on them |
| Admin record (`audit_record`) | daily, 05:30 UTC | the day's changes to teams, keys and models, written once to S3, each record linked to the one before |
| Price check (`price_check`) | Mondays, 07:00 UTC | compares the usage records' cost with Cost Explorer for last week, and warns when they differ by more than `price_check_above` |
| Issuers' keys (agents by OIDC) | hourly | fetches each identity issuer's public keys for the door, which has no internet route |

The eval gate, the guardrail scorecard and the retirement re-test run from your onboarding repository's workflows, as on
Google Cloud ([Governance and people](governance.md#the-eval-gate-scorecard-and-re-test)).

## Alarms

CloudWatch alarms go to the e-mail address in `alarm_email` (SNS; confirm the subscription e-mail once): server errors
at the door, a door copy unhealthy, database storage running low, a team at 80% of its budget, and, with agents by
OIDC, a failed or stale refresh of the issuers' keys.

## A second region with failover

Off by default. With `second_region`, the second region gets its own network (peered to the first), VPC endpoints,
internal load balancer, Redis and door copies:

```hcl
second_region = { region = "eu-west-1", availability_zones = ["eu-west-1a", "eu-west-1b"] }
```

- **The address fails over in DNS.** AWS has no internal load balancer across regions, so `door.<domain>` is a pair of
  Route 53 failover records: the first region's load balancer while it has a healthy door copy, else the second's.
  Apps' own security groups need 443 to both regions' load balancers.
- **One database, with a copy in the second region** (`db_replica`, on by default with a second region). Every task
  reaches the database as `db.<domain>`.
- **Limits per region.** Each region has its own Redis, so a team's per-minute limits are counted per region, as on
  Google Cloud. Budgets are in the database and shared.
- **Another region gets copies** of the door's secrets and each team's app key (Secrets Manager replicas, so an app
  there reads its key in its own region), the images (ECR replication) and the platform's Bedrock guardrails.
- **The key desk, the developers' door, the dashboard, the admin service and the jobs** stay in the first region.
  Teams that keep their words, and agents by OIDC, are served by the first region, or by a second stack in the same
  region.

**Tested in one region.** `second_region.region` may be the first region: the second stack then runs beside the first.
That proves the failover, the database copy's promotion and return, and the upgrade lane, in an account limited to one
region, which is how it was tested live. It does not prove the delay between regions or the copying to another region.

Cost: about **US$0.30 an hour** more at the defaults (door copies, endpoints, load balancer, Redis and the database
copy), two Route 53 health checks (about US$0.50 a month each), the replicated secrets (US$0.40 a month each) and
US$0.02 per GB across the peering.

### Why about four minutes

Measured live: **about four minutes** from the last door copy in the first region stopping to every call answered by
the second region (3 minutes 50 seconds of refused calls under steady load), and **no failed call on the way back**.
Google Cloud's global load balancer is quicker (1 call lost in 379).

Route 53 cannot reach private addresses, so its health check reads the CloudWatch metric behind an alarm (the load
balancer's healthy door copies), not a request to the door. When the last copy goes, the load balancer stops publishing
that metric altogether; Route 53 waits until it has had no data for its whole look-back window (about three to four
minutes) before it calls the first region unhealthy, and apps follow within the record's 60-second lifetime.

A faster design exists: an alias record that "evaluates target health" on the load balancer, where Route 53 reads the
target groups itself (probably under a minute). It is not used, because Route 53 then judges the whole load balancer:
if any of its other services (the admin service, the key desk, the developers' door) had no healthy copy, the door
would move to the second region too, though the door itself was well. A deliberate trade: a slower failover that only
ever moves for the door.

## The database copy: failover and return

When the first region is lost, `clouds/aws/scripts/db_failover.sh` promotes the copy in the second region, points
`db.<domain>` at it and restarts the doors in both regions. Later, `db_failback.sh` copies the data back, points the name
back, restarts the doors and deletes the promoted copy; the next deploy makes a new one. In between, `deploy.sh` refuses
to plan, apply or upgrade. Keep the platform's `db_failover` output somewhere you can reach when the first region is
down.

Measured live under steady load: failover 5 minutes, return 4 minutes, **971 calls and none failed**. What is lost: in
a real outage, the seconds of spend not yet copied. In a drill (the first database still up), the spend written to the
first database during the promotion, and to the copy in the half minute between the return's copy and the restart.

`db_multi_az = true` is a separate, simpler protection: a standby in the other zone of the same region, which AWS
switches to by itself.

## The upgrade lane

As on Google Cloud: put a new LiteLLM digest in `gateways/litellm/LITELLM_IMAGE` and run `deploy.sh upgrade` (or the
`deploy-aws` workflow with `upgrade`). It needs a second region.

1. The new images are built; LiteLLM's signature is verified first, and an unsigned image is refused.
2. The migration, the admin service and the **second region's door** take the new image; the first region's door keeps
   the old one.
3. The runner checks that LiteLLM still accepts the way keys are made, and applies the settings.
4. Only then does the first region's door move.

A failure stops the lane with the first region untouched. Tested live: with a good image, the second door moved first
and the first door six minutes later. With an image that could not start, the check failed and the lane stopped; the
first door kept serving on the old image throughout, and ECS rolled the second door back by itself. The admin service
stays on the new image, restarting, so keys cannot change until you put things right: fix the image or go back to the
earlier digest, and run `deploy.sh all`.

## Tearing down

`clouds/aws/scripts/deploy.sh destroy` (with `deletion_protection = false` applied first). It also deletes the secrets
the door makes while it runs (the agents' map and the issuers' keys), and running it again on an empty platform is safe.
The records' buckets stay until their Object Lock retention ends; see [Deploy](deploy.md#tear-down).
