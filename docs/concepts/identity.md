---
title: "Identity: agents and people"
description: "Two kinds of caller, two ways in, no fallback between them: agents sign in with their own OIDC identity, and people get their own key from the key desk by signing in. Since 1.1.6, on any edition."
---

# Identity: agents and people

OneDoorAI has two kinds of caller, and they sign in in two different ways. Neither way falls back into the other.
Both ways are new in 1.1.6, work on any edition, and are off unless your settings name them.

| | People | Agents |
|---|---|---|
| Who | a team member using a coding tool or an app | a program acting on its own (a service, a scheduled job, an AI agent) |
| How | a personal key, provisioned by the key step | its own identity token, sent to the door on every call |
| Listed in | the team file's `members` | the team file's `agents` |
| Checked against | team members only | the agents' map only |

- The agent path reads only the agents' map. It never reads team members, never matches by email, and refuses a token
  whose issuer and subject are not in the map.
- People never send identity tokens to the door. On the Google Cloud edition their personal key is a secret only they
  can read; on any edition the key desk (when it is on) gives a signed-in person their own key and nothing else.
- Each side has its own audience per issuer (`door_audience`, `keydesk_audience`). A token minted for one is refused by
  the other. The settings refuse the same audience for both, and the same identity as both an agent and a member.

Agents with a Google identity, on the Google Cloud edition, are unchanged since 1.1.3
([agents and tools](../google-cloud/agents.md#signing-in-with-its-google-identity)).

## Agents with an OIDC identity

![Agents sign in with their own OIDC identity: the token, the door's checks, the agent's own key](../assets/images/11-agents-oidc.png)

Any OpenID Connect provider that issues signed JWT access tokens can sign agents in, through the `oidc` identity
adapter (`pip install "onedoorai[oidc]"` outside the images). The catalogue allow-lists each issuer:

```yaml
identity_issuers:
  - name: acme                                   # the name team files use
    issuer: https://idp.example.com/realms/acme  # exactly as the provider writes it in `iss`
    door_audience: onedoorai-door                # the audience the door requires
    keydesk_audience: onedoorai-keydesk          # the audience the key desk requires (if it is on)
    # jwks_uri: https://...                      # else read from the issuer's discovery document
    # algorithms: [RS256, ES256]                 # the default; none and HS* are always refused
    # leeway: 60                                 # seconds of clock difference allowed
    # kind: generic                              # or entra (how members are matched at the key desk)
    # single_tenant: false                       # true: the issuer has one tenant (members may match by verified email)
    # allowed_groups: []                         # people only: sign-in needs one of these groups
```

The team file names the agent by issuer and subject, and lists the models it may use (required for an OIDC agent):

```yaml
agents:
  - name: billing-bot
    identity: {issuer: acme, subject: 6a1f0c2e-1111-4d2b-9c0a-000000000001}
    models: [code]
    daily_usd: 2
    rpm: 20
```

`subject` is what the provider puts in the token's `sub` for that client ([provider notes](#provider-notes)). The agent
gets its own LiteLLM key, with its own models, `daily_usd`, `rpm` and tools; never the team key. The usage record names
the agent. Nothing is inferred: no email matching, no team key, no fallback to another way in.

On the Google Cloud edition the gateway has no internet route, so the issuer's keys are published to it by a job of its
own: [OIDC agents and the key desk](../google-cloud/oidc.md).

### What the door checks

Every check is required; any failure is a 401.

- `iss` is exactly one allow-listed issuer (no trailing-slash or case folding).
- `alg` is in the issuer's `algorithms` (never `none` or `HS*`), and the signature verifies against the issuer's keys.
- `aud` contains the issuer's `door_audience`.
- `exp` and `iat` are present, and the token lives at most one hour (`exp - iat`, plus the leeway).
- `exp` and `nbf` are within the leeway (60 seconds by default).
- `sub` is present, and `(issuer, sub)` is an agent in the agents' map. A stopped agent is refused.

### Keys that cannot be had

An unknown key id makes the door fetch the issuer's keys once; another unknown key id within a minute does not. If the
issuer's keys cannot be had at all (never fetched or published), the call is a 503 `identity_unavailable`, never a pass
([errors](../reference/contract.md#2-errors)). Once the door has keys, a failed refresh keeps it verifying with them.

### Provider notes

| Provider | Level | What to set | The agent's `sub` |
|---|---|---|---|
| Keycloak | **Certified** (`against keycloak-26.4.7`, both editions) | an **audience mapper** on the client, adding `door_audience` (else `aud` is `account` or absent). Access tokens last 5 minutes by default | the client's service-account user id |
| Microsoft Entra ID | Community | an app registration exposing an application ID URI used as `door_audience`; `kind: entra`. Access tokens last 60 to 90 minutes by default, more than the one-hour limit: set a token lifetime policy of one hour or less for the app | the service principal's object id |
| Okta | Community | a **custom authorisation server**: access tokens from the org authorisation server cannot be validated by anyone but Okta | the client id |
| Auth0 | Community | an API whose identifier is `door_audience`, and `audience` on every token request: without it Auth0 issues an opaque token | `<client id>@clients` |

Keycloak is the provider OneDoorAI tests live. Entra ID, Okta and Auth0 are **Community**: documented and unit-tested
against the provider's published behaviour, with no live guarantee ([levels](adapters.md#the-levels-in-117)).

## Groups

Team files are the only source of membership, models, budgets and limits. An identity provider's groups never add
anyone to a team and never grant a model. `allowed_groups` on an issuer only refuses a person's sign-in when none of
their groups matches. A team file with `groups:` is refused.

## Stopping an agent

At once, from the runner or by an operator with the admin service:

```sh
onedoorai agents stop --team payments --agent billing-bot
```

This blocks the agent's own key in LiteLLM. LiteLLM keeps the block in its database, so every instance of the door
refuses the key within its key cache time (30 seconds). Then set `stopped: true` on the agent in its team file, in the
same change window: the key step keeps a stopped agent's key blocked, and the door also refuses an OIDC agent the
agents' map marks stopped. `onedoorai agents start` undoes the block; remove `stopped` from the team file with it.

## People and the key desk

![People and the key desk: sign-in with PKCE, member matching, the key in the keychain, the audit](../assets/images/13-key-desk.png)

The key desk gives a signed-in person their own personal key, and nothing else. A developer signs in through their
company's identity provider in the browser, and the key lands in their operating system's keychain. It is off unless a
member is on it.

### Turn it on

The catalogue names the identity provider with an audience for the key desk, and a team puts members on it
(`keydesk: true` on a member, or on the team for all its members):

```yaml
# catalogue.yaml
identity_issuers:
  - {name: acme, issuer: "https://idp.example.com/realms/acme", keydesk_audience: onedoorai-keydesk, single_tenant: true}
key_desk: {key_days: 7}            # how long a key-desk member's key lasts: 1 to 30 days, 7 when left out
```
```yaml
# teams/orders.yaml
members:
  - name: developer-one
    identity: {issuer: acme, subject: 3f2c...}     # the token's sub (Entra ID: the user's object id)
    email: developer@example.com
    keydesk: true
```

Where it runs: on Google Cloud the service `<name>-keydesk` behind the internal load balancer at `keydesk.<domain>`
([the key desk on Google Cloud](../google-cloud/oidc.md#the-key-desk-behind-the-internal-load-balancer)); on the open
edition the Compose profile `keydesk` at `127.0.0.1:4004`, behind your TLS proxy. On the open edition, run
`sudo ./setup.sh` again (it adds the key desk's own S3 identity, which may only write its audit objects), then
`docker compose restart seaweedfs`; add `keydesk` to `COMPOSE_PROFILES`, apply the settings and run the key step. The
key desk reads its members at start: after a change to who is on it, `docker compose restart keydesk`.

### Signing in

```bash
pip install "onedoorai[login]"                     # keyring: Windows Credential Manager, macOS Keychain, Secret Service
onedoorai login --settings login.json              # the settings file your platform team gives you
onedoorai run --team orders -- codex               # the tool gets LLM_KEY (and OPENAI_API_KEY) in its environment only
```

`login.json` holds the key desk's address and your provider's details:
`{"desk": "https://keydesk.llm.internal.example.com", "issuer": "https://idp.example.com/realms/acme", "client_id": "onedoorai-cli"}`
(Entra ID adds `"scope": "api://.../.default"`, Auth0 `"audience"`).

- `login` signs you in through the browser (authorisation code with PKCE, back to 127.0.0.1 only), stores the key in your
  keychain, or in a file only you can read where there is none, and never prints it. In more than one team, add
  `--team`.
- `--device` signs in on a machine with no browser, by a code entered on another device. It works only when the
  settings say `"device_flow": true`: device codes can be phished, so many organisations turn it off. Prefer the
  browser.
- `onedoorai run -- <tool>` hands the key to a tool in its environment only.

To install with every dependency pinned by hash (the release's `requirements/cli.txt`):
`pip install --require-hashes -r requirements/cli.txt && pip install --no-deps onedoorai==1.1.7`.

### Who you are

The key desk checks the token (an allow-listed issuer, its signature, `aud` equal to `keydesk_audience`, its lifetime),
then matches it to a team member in this order. The first rule that applies decides:

1. **Issuer and subject**: the member's `identity: {issuer, subject}` equals the token's issuer and `sub`.
2. **Entra ID** (an issuer with `kind: entra`): the recorded `subject` is the user's object id, compared with the
   token's `oid`, and the token's `tid` must be the tenant in the issuer URL. Entra's `sub` differs per application and
   is not used.
3. **Email, last**: only a verified email (`email_verified: true`), only from an issuer with `single_tenant: true`, and
   never for a member who has an `identity`.

Rules that point at different members are refused and audited. No match is a 403. Record the `identity` wherever you
can: an email can be reassigned, a subject is not. Groups only refuse a sign-in (`allowed_groups`); team files stay the
only source of membership.

### What it can do, and what it cannot

- **One endpoint**, `POST /keydesk/v1/key`, answers with the caller's own key; nothing lists keys or takes a member's
  name. It never makes, extends or deletes a key: the key step does that.
- **Its own service**, with no master key, no database and no admin access. It holds no master key, database address
  or admin address, and refuses to start with any of them in its environment.
- **Limits**: 10 retrievals an hour a person, 30 requests a minute an address.
- **Audit**: every retrieval and refusal is a log line and a write-once audit object
  (`evidence/audit/keydesk-<time>-<id>/event.json`). If the object cannot be written, no key is returned.

### Keys of key-desk members are short

They last `key_days` (7 by default, 1 to 30). The daily key step makes the next one 2 days before the current one
expires (`<team>.<handle>.1`, `.2`, ...), keeps at most two live, and deletes expired ones. The key desk always hands
out the newest. A person runs `onedoorai login` again when their key is renewed. Members not on the key desk keep their
keys and durations as before.

### When someone leaves

Do the first two steps on the day they leave, in this order:

1. **Block every key they have, now.** The key step's revoke blocks each generation (`<team>.<handle>`, `.1`, `.2`,
   ...); the door refuses them within 30 seconds (its key cache):

    ```bash
    onedoorai keys revoke --team orders --member developer-one                          # Google Cloud: through the admin proxy, as for the key step
    docker compose run --rm runner keys revoke --team orders --member developer-one     # open edition
    ```

2. **Disable them at the identity provider.** They can no longer sign in, so the key desk cannot give them a key. An
   access token issued before the disable is still accepted by the key desk until it expires (the provider's access
   token lifetime: 5 minutes in Keycloak's default realm), because the key desk checks a token's signature and claims,
   not the provider, on each request. Doing step 1 first closes that window: a key fetched with such a token is already
   blocked. Keep people's access tokens short at the provider.
3. **Remove them from the team file** in a pull request. When it is merged, the key step deletes their keys, their
   secret (Google Cloud) or their members folder copy (open edition).
4. **Check the audit objects** (`evidence/audit/keydesk-*`) for their last retrievals.

A key they copied elsewhere stops working at step 1, and would anyway expire within `key_days`.

## What was tested

In the live test of 1.1.6 (3 December 2026), with Keycloak 26.4.7, on both editions: an agent answered; an issuer not
allowed, an unknown subject, a wrong audience, a person's token at the door, an expired token and a two-hour token were
each refused with 401; a stopped agent was refused at once and answered again after `agents start`. At the key desk, a
member got exactly `{key, team, member}`; an unverified email, an outsider, a foreign issuer, an agent's token and a
person with no allowed group were refused; asking for another member returned your own key; one write-once audit
object per request. `onedoorai login` ran on Windows 11 with the browser and the Windows Credential Manager. The test
found that a token issued before a person was disabled still got their key for the rest of its life (295 s left): kept,
and the leaver steps above say to revoke the key first. Entra ID, Okta and Auth0 were not tested live.
