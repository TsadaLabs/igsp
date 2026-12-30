---
title: Integration guide
nav_order: 2
---

# Integration guide

**iGSP 2.0.0-draft.1** · [Provider contract]({{ "/spec/igsp-providers.yaml" | relative_url }}) · [Platform contract]({{ "/spec/igsp-platforms.yaml" | relative_url }}) · [Migration from 1.0]({{ "/changelog.html" | relative_url }})

This guide specifies the request signing, validation and state transitions that accompany the two OpenAPI files. All examples use synthetic identifiers and game currency EUR.

[Explore the interactive example](https://tsadalabs.com/igsp?utm_source=igsp&utm_medium=referral&utm_campaign=igsp&utm_content=guide) or go straight to the [Tsada Casino adapter](https://github.com/TsadaLabs/casino/blob/main/docs/igsp.md) and [Tsada RGS sandbox setup (Russian)](https://github.com/TsadaLabs/rgs/blob/main/docs/tsada-casino-integration.ru.md).

## 1. Agree on the connection

Configure both peers for `igsp-tsada-v1`. Exchange the operator code, key ID, provider API origin, player origin, wallet URL, exact lobby return URL and optional embedding origin. Use TLS, verify the expected peer and disable automatic redirects for server requests. A change of path or authority changes the signed request.

| Caller | Method and path | Purpose | Signing direction |
| --- | --- | --- | --- |
| Casino | `GET /igsp/v1/providers` | Read studios | launch |
| Casino | `GET /igsp/v1/games` | Read games | launch |
| Casino | `POST /igsp/v1/sessions` | Create a launch | launch |
| RGS | `POST /igsp/v1/wallet` | Read balance or submit a transaction | wallet |
| Casino | `GET /igsp/v1/rounds/{round_id}` | Reconcile one round | launch |

For the Tsada sandbox, use operator and key IDs matching `^[a-z][a-z0-9-]{1,39}$`. The operator name `local` is reserved. Provision two distinct keys of at least 64 bytes each through a secure channel. Configure tags `sandbox.<operator>.launch` and `sandbox.<operator>.wallet`. Wallet sessions require a test wallet enabled on both sides. Demo sessions never call the casino wallet.

## 2. Sign each request

Use HTTP Message Signatures with label `rgs` and algorithm `hmac-sha256`. Send exactly one `X-Operator-ID`, `Signature-Input` and `Signature`. Use a message-signature library to construct the signature base from the original request. Cover these components in order.

| Request | Covered components |
| --- | --- |
| GET | `@method` `@authority` `@path` `@query` `x-operator-id` |
| POST wallet | `@method` `@authority` `@path` `@query` `content-type` `content-digest` `x-operator-id` |
| POST sessions | `@method` `@authority` `@path` `@query` `content-type` `content-digest` `x-operator-id` `idempotency-key` |

- Include `keyid`, `alg`, the direction-specific `tag`, Unix timestamps `created` and `expires`, and a fresh random `nonce` of 16–128 characters. Use a positive validity interval of at most 30 seconds. Reject expired or stale requests.
- Send GET without a body. For POST, send exactly `Content-Type: application/json` and a `Content-Digest` field of the form `sha-256=:<base64>:` over the transmitted UTF-8 bytes. Both command handlers limit the body to 8192 bytes. Avoid duplicate headers, duplicate JSON keys and unrecognized command fields.
- Validate the operator, direction, signature and body digest before processing. Atomically claim the authenticated nonce for its tag and key ID across all replicas until expiry. Reject reuse.
- Sign retries again with a new nonce. Preserve the command identity. The session endpoint uses `Idempotency-Key`. The wallet uses `transaction_id` in the body for writes and accepts neither a query string nor an idempotency header.
- Keep keys, signatures, session bodies, launch URLs and replay tickets out of logs and analytics. Correlate records using non-secret references.

## 3. Import the catalog

Read studios first and then games. Begin with `GET /igsp/v1/providers?limit=50` and `GET /igsp/v1/games?limit=50`. Page size defaults to 50 and must be 1–200. Send each query parameter at most once. The [provider examples]({{ "/providers.html" | relative_url }}) include full studio and game records.

1. Treat each resource as its own snapshot. Require stable `meta.as_of`, unique IDs, `meta.returned` equal to the page size actually received, and `meta.has_more` consistent with a non-null `cursor.next`.
2. Follow each opaque cursor with the same operator, resource, limit and `updated_after`. Stop when `next` is null. Discard incomplete scans. On HTTP 410 restart from the last committed boundary or take a full snapshot.
3. Resolve every `provider_id` to an imported studio. Refresh studios on an unknown reference. Only commit the data and its timestamp after validating all pages and relationships.
4. Full snapshots contain active records. Disable absent records only after a complete full snapshot. For incremental reads pass the previous `meta.as_of` as `updated_after`. Apply changes in `(updated_after, as_of]`, including `inactive` records. Preserve unmentioned records.

Tsada RGS supports both modes. Tsada Casino currently imports full snapshots of up to 500 pages of 100 items per resource. It requires short codes for games, studios and categories, and accepts image URLs only from the configured API or player origin. Use `thumbnail` when no matching `images` variant exists.

Before launch check that both records are active, the game allows the device and currency, and the country is outside `restricted_countries`. Apply the casino's own restrictions as well. Respect `has_demo`. Tsada RGS can advertise `tablet`, while the current casino launch interface accepts `desktop` and `mobile`. Use the intersection of supported devices.

A missing optional feature flag means unknown. The flags for jackpots, bonus buys and free spins describe game mechanics. They do not create separate wallet commands. The string `"0.96000000"` represents 96% theoretical RTP. Omit RTP when it varies across playable modes.

## 4. Launch a session

Choose a unique `Idempotency-Key` per intentional launch, up to 256 UTF-8 bytes. Send it on the signed POST. The two request shapes are mutually exclusive.

**DemoSession**

```json
{"is_demo":true,"game_id":"orbit-spin","currency":"EUR","device":"mobile","language":"en","lobby_url":"https://platform.example.invalid/lobby"}
```

The RGS supplies the demo balance. Omit player, country, session and wallet data. The casino still checks country restrictions before launching.

**WalletSession**

```json
{"is_demo":false,"game_id":"orbit-spin","currency":"EUR","device":"desktop","language":"de","country":"DE","player_id":"player-7","session_id":"session-8","lobby_url":"https://platform.example.invalid/lobby"}
```

The casino assigns the player and session references and determines country on the server. Keep the same binding for every wallet call. Register the exact HTTPS lobby URL before sending it. Tsada Casino always sends this field. An unregistered URL or a player without return navigation support can produce HTTP 403.

**Launch**

```json
{"session_ref":"launch-12","url":"https://provider.example.invalid/launch/illustration","expires_in":60,"presentation":"redirect"}
```

On HTTP 201 retain the RGS `session_ref` separately from the casino `session_id`. Verify the configured API origin and the exact `/launch/<code>` path before opening. Send `Cache-Control: no-store` and `Referrer-Policy: no-referrer` on responses carrying launch URLs. For `iframe`, agree on permitted origins and embedding policy. Accept `igsp:close` only from the expected player origin and frame window. Closing the view leaves accepted stakes payable.

A lost response permits a retry with the original key and parameters. Different parameters under that key conflict with HTTP 409. The code is single-use. Its lifetime starts at first issuance. Tsada RGS may repeat `expires_in: 60` on a retry even if some time has passed. Do not restart the timer. After expiry or redemption a deliberate new launch needs a fresh key.

## 5. Operate the wallet

Use one operator, player, session, game and game currency throughout a round. Preserve identifier spelling and case. Represent round IDs as strings from `"1"` through `"9223372036854775807"` without leading zeros. Use decimal strings with exactly two fractional digits and no exponent, sign or grouping. The maximum is `"9007199254.74"`. Amounts must be positive. A balance may be zero. Any wallet currency conversion and fractional accounting remain internal to the casino.

**BalanceRequest**

```json
{"action":"balance","player_id":"player-7","session_id":"session-8","game_id":"orbit-spin","currency":"EUR"}
```

**BalanceResponse**

```json
{"currency":"EUR","balance":"20.00"}
```

**BetRequest**

```json
{"action":"bet","type":"bet","round_id":"42","transaction_id":"stake-9","amount":"1.25","player_id":"player-7","session_id":"session-8","game_id":"orbit-spin","currency":"EUR"}
```

**AppliedResponse**

```json
{"status":"applied","transaction_id":"stake-9","operator_transaction_id":"ledger-81","balance":"18.75","currency":"EUR"}
```

Alternatively, if the stake cannot be funded, return HTTP 200 with a final refusal and no posting.

**RejectedResponse**

```json
{"status":"rejected","transaction_id":"stake-9","reason":"INSUFFICIENT_FUNDS"}
```

### Choose one outcome for an applied bet

For a win, send a new transaction with the original stake ID. In this example the resulting balance is `"22.25"`.

**WinRequest**

```json
{"action":"win","type":"win","round_id":"42","transaction_id":"win-9","bet_transaction_id":"stake-9","amount":"3.50","player_id":"player-7","session_id":"session-8","game_id":"orbit-spin","currency":"EUR"}
```

For a void round, instead return the exact stake once. Here the resulting balance is `"20.00"`. The refund type is `bet`.

**RefundRequest**

```json
{"action":"refund","type":"bet","round_id":"42","transaction_id":"void-9","bet_transaction_id":"stake-9","amount":"1.25","player_id":"player-7","session_id":"session-8","game_id":"orbit-spin","currency":"EUR"}
```

For a loss, send no credit. The casino confirms closure through round history. A session expiry or pause must still allow valid settlement of previously accepted stakes. Enforce one bet per round, at most one terminal credit, distinct command IDs, matching bindings and a full refund amount.

### Preserve the accounting outcome

Process each write atomically. Scope the transaction ID to the operator. Check for an existing receipt before re-evaluating the current balance or session. Store the command and its applied or rejected receipt durably with the ledger effect. Replay the original receipt for identical input. Return HTTP 409 for a changed command under the same identity.

| RGS observation | Required handling |
| --- | --- |
| HTTP 200 with a valid applied receipt | Match the original transaction ID and currency. Record the casino reference and resulting balance. |
| HTTP 200 with a valid rejected receipt | Record the refusal and reason. Do not assume a credit was settled. |
| HTTP 400, 401, 403, 409 or 422 | Block the command for investigation. Do not automatically issue another transaction. |
| Timeout, other HTTP failure, missing or malformed receipt, wrong ID or currency | Keep the outcome unknown. Reconcile or retry the same command with a fresh signature. Never assign a replacement ID to an uncertain write. |

The wallet may return an empty error body. Check HTTP status before attempting JSON decoding. Provider application errors can include `error`, `message` and `status`.

## 6. Reconcile losses

Read `GET /igsp/v1/rounds/42` with the launch direction credentials. The RGS returns only wallet rounds visible to this operator. For the loss branch of the previous example the response is as follows.

**Round**

```json
{"round_id":"42","status":"CLOSED","transactions":[{"round_id":"42","transaction_id":"stake-9","operator_transaction_id":"ledger-81","action":"bet","amount":"1.25","currency":"EUR","status":"applied","created_at":"2026-12-01T09:00:00Z"}]}
```

Mark an unpaid stake as lost only if the round ID matches, state is `CLOSED`, and there is exactly one transaction, the original applied bet with matching ID, amount and currency. Check again that no credit has closed it locally. The balance remains `"18.75"`. Reading history must never create a ledger entry.

Leave `OPEN`, `BET_PENDING`, `WIN_PENDING`, `REFUND_PENDING`, `HELD`, missing or inconsistent results unresolved. Reconcile `REJECTED` and `REFUNDED` against receipts. A temporary `replay_url` is optional once a result can be disclosed.

## Acceptance checks

Use a synthetic wallet. Run the following cases independently and verify both journals.

| Test | Expected result |
| --- | --- |
| Import two pages, then withdraw one game | Stable snapshot while paging. The next delta marks the game inactive. |
| Replay a signed request, then re-sign the same command | Reused nonce rejected. Fresh signature and same input yield the original receipt. |
| Redeem a launch twice or retry after expiry | No second redemption or extra lifetime. |
| Lose the response after debiting 1.25 from 20.00 | Retry yields the same ledger reference and 18.75. Exactly one debit. |
| Change the amount on that retry | HTTP 409 and no new posting. |
| Repeat an insufficient-funds refusal after topping up | Same rejected receipt. No debit for that ID. |
| Deliver a win after launch expiry | One valid credit against the original stake. |
| Submit a partial refund, then a valid full refund with a distinct ID | Reject the partial refund. Restore the stake once. |
| Read missing, pending and finally closed loss history | Only the matching closed round closes the bet. No additional wallet posting. |

### Check the specification locally

Run the following from the iGSP repository to check both contracts, the JSON examples in this guide, and boundary cases.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt
make test
```

With a local checkout of [Tsada RGS](https://github.com/TsadaLabs/rgs), run `make test RGS_SPEC=../open-rgs/api/igsp.yaml` using the path to its OpenAPI 3.0 profile. This also checks request and success examples in both directions. The runtime scenarios above require running peers.
