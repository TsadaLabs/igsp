# iGSP — iGaming Standard Protocol

**2.0.0-draft.1** · [Standard](https://tsadalabs.github.io/igsp/) · [Integration guide](https://tsadalabs.github.io/igsp/integration-guide.html) · [Migration from 1.0](https://tsadalabs.github.io/igsp/changelog.html) · [MIT license](LICENSE)

iGSP is an open standard developed by [TsadaLabs](https://tsadalabs.com/) for communication between casino platforms and remote game servers. The casino owns the wallet. The RGS runs the game and records the result.

## Implement the protocol

| You are building | Implement | Call |
| --- | --- | --- |
| Casino platform | [Wallet API](spec/igsp-platforms.yaml) | Catalog, launch and round history |
| Game provider | [Provider API](spec/igsp-providers.yaml) | Balance, bet, win and refund |

The draft describes the `igsp-tsada-v1` profile. Both peers keep the `/igsp/v1` path prefix. Existing 1.0 integrations can use the [archived contracts](spec/v1/) while planning a migration.

## TsadaLabs open-source ecosystem

[![Tsada Casino requests games, launches and round history from Tsada RGS. The RGS calls the casino wallet through iGSP.](https://tsadalabs.com/igsp-architecture.svg)](https://tsadalabs.com/igsp?utm_source=github&utm_medium=referral&utm_campaign=igsp&utm_content=igsp_readme_diagram)

| Project | Role | Start here |
| --- | --- | --- |
| [Tsada Casino](https://github.com/TsadaLabs/casino) | Open-source casino platform for player accounts, lobby and wallet | [Casino docs](https://tsadalabs.com/docs/casino) |
| [Tsada RGS](https://github.com/TsadaLabs/rgs) | Open-source remote game server for slots and instant games | [RGS docs](https://tsadalabs.com/docs/rgs) |
| [iGSP](https://github.com/TsadaLabs/igsp) | Open standard for game launches, wallet calls and round history | [Integration guide](https://tsadalabs.github.io/igsp/integration-guide.html) |

[Follow one sandbox round](https://tsadalabs.com/igsp?utm_source=github&utm_medium=referral&utm_campaign=igsp&utm_content=igsp_readme) from launch to settlement. The example links to the relevant code in both repositories. Use synthetic funds only.

The [casino adapter](https://github.com/TsadaLabs/casino/blob/main/docs/igsp.md) and [RGS profile](https://github.com/TsadaLabs/rgs/blob/main/api/igsp.yaml) demonstrate a private sandbox connection. Other platforms and providers can implement the same contracts.

## Validate changes

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt
make test
```

For a separate checkout of Tsada RGS, run `make test RGS_SPEC=../rgs/api/igsp.yaml` with its actual path. This checks the examples in both directions. Run `bundle install` and `make serve` to preview the documentation at [localhost:4000/igsp/](http://localhost:4000/igsp/).
