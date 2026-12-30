---
title: iGSP — iGaming Standard Protocol
nav_order: 1
---

# iGSP — iGaming Standard Protocol

**2.0.0-draft.1** · [Integration guide]({{ "/integration-guide.html" | relative_url }}) · [Migration and changelog]({{ "/changelog.html" | relative_url }})

iGSP is an open protocol for connecting a casino platform to a remote game server (RGS). The casino owns the wallet. The RGS runs the game and records the round. Each side can retry a command after a lost response without repeating the financial effect.

This draft documents the exchange implemented by [Tsada Casino](https://github.com/TsadaLabs/casino), an open-source casino platform, and [Tsada RGS](https://github.com/TsadaLabs/rgs), an open-source remote game server for slots and instant games. Their reference integration uses a sandbox wallet.

## Choose your side

| If you build | Implement | Call |
| --- | --- | --- |
| A casino platform | [Wallet API]({{ "/platforms.html" | relative_url }}) | Catalog, launch and round history |
| A game provider | [Provider API]({{ "/providers.html" | relative_url }}) | Balance, bet, win and refund |

Download the standalone OpenAPI 3.1 contracts for the [platform]({{ "/spec/igsp-platforms.yaml" | relative_url }}) and [provider]({{ "/spec/igsp-providers.yaml" | relative_url }}).

## Follow one round

1. The casino imports studios and games, checks availability and requests a one-time launch.
2. The RGS uses the casino wallet for a stake. An accepted stake has an RGS transaction ID and a casino ledger reference.
3. The RGS sends a win or a full refund when applicable. For a loss, the casino verifies the closed round against its original stake.

## Version compatibility

Select **`igsp-tsada-v1`** on both sides. The HTTP prefix stays **`/igsp/v1`**. The document's major version marks breaking changes from the original 1.0 draft. There is no automatic version negotiation. [Existing 1.0 integrations]({{ "/changelog.html" | relative_url }}#archive) can pin their original files.

[MIT license](https://github.com/TsadaLabs/igsp/blob/main/LICENSE) · [Source and validation tests](https://github.com/TsadaLabs/igsp)
