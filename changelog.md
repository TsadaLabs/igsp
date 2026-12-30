---
title: Migration and changelog
nav_order: 3
---

# Migration and changelog

## 2.0.0-draft.1

The two current OpenAPI files describe the deployed wire profile `igsp-tsada-v1`. The version of the original Tsada profile document (`1.0.0-draft.1`), the HTTP path (`/igsp/v1`) and the iGSP document version are independent.

### Migrating from iGSP 1.0.0

| Area | Change to make before switching peers |
| --- | --- |
| Routing | Keep the three provider paths under `/igsp/v1`. Register `POST /igsp/v1/wallet` instead of the former game-provider hook. Add signed round reads. |
| Authentication | Replace Bearer, `X-Timestamp` and `X-Signature` with HTTP Message Signatures, an operator ID, a nonce and separate directional credentials. |
| Catalog | Map UUIDs to stable game and studio codes. Use category codes, game-level country restrictions and fixed-width RTP strings. Import the new availability fields and retain `as_of` per resource. Keep local age and verification rules. |
| Launch | Supply `Idempotency-Key`, explicit mode, device and language. Drop `balance` and `player_name`. Replace `return_url` with a registered `lobby_url`. Only wallet launches carry country, player and session IDs. Handle both presentation modes and a single-use URL. |
| Wallet | Encode amounts as decimal strings. Include the game and session for balance reads. Use positive decimal round identifiers for every write and reference the original bet for wins and refunds. |
| Accounting | Preserve the RGS ID in `transaction_id`. Store the casino reference in `operator_transaction_id`. Check the receipt status even on HTTP 200. |
| Closure | Remove `finished`. Verify a loss from authenticated history. Never send a zero-value win. |

The profile supports one stake and at most one final win or full refund. Multiple debits per round, partial settlement, tips, separate tournament or jackpot credits, and standalone freespin or rollback actions have no mapping in this draft. Keep incompatible flows on their existing integration until both parties agree on a suitable profile.

### Cutover checklist

1. Pin the current profile for outstanding rounds and pending retries. Keep their original transaction identifiers and routing.
2. Configure the new peer separately. Run the [integration checks]({{ "/integration-guide.html" | relative_url }}#acceptance-checks) with synthetic funds.
3. Enable new launches only after the wallet and history endpoints work in both directions. Never duplicate a financial command across versions.
4. Reconcile outstanding rounds before retiring old credentials or routes.

## Archive

**1.0.0 — October 2025.** The initial draft defined catalog discovery, sessions and four wallet actions. The [original guide](https://github.com/TsadaLabs/igsp/blob/83493d13650773ead9235cd6cf08b69b73bd16c1/integration-guide.md), [provider YAML]({{ "/spec/v1/igsp-providers.yaml" | relative_url }}) and [platform YAML]({{ "/spec/v1/igsp-platforms.yaml" | relative_url }}) are retained for existing integrations.

Known issues in the archived files include different base URLs in examples, a session game ID declared as `type: uuid`, and overlapping wallet response schemas. The new contracts use full paths, explicit string formats and disjoint response shapes. The archive preserves the original bytes.
