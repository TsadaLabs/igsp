"""Run from the repository root with make test. No network or live accounts required."""
import json
import os
import re
import unittest
from decimal import Decimal
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from openapi_schema_validator import OAS30Validator
from openapi_spec_validator import validate


def load(role):
    return yaml.safe_load(Path(f"spec/igsp-{role}.yaml").read_text())


provider, platform = load("providers"), load("platforms")
contracts = (provider, platform)
prefix = "/igsp/v1/"
wallet = platform["paths"][prefix + "wallet"]["post"]
sessions = provider["paths"][prefix + "sessions"]["post"]


def checker(doc, schema):
    # Keep local JSON pointers rooted at the appropriate standalone contract.
    root = {"components": doc["components"], "allOf": [schema]}
    return Draft202012Validator(root, format_checker=FormatChecker())


def named(doc, name):
    return checker(doc, doc["components"]["schemas"][name])


def media(op, status=None):
    item = op["requestBody"] if status is None else op["responses"][status]
    return item["content"]["application/json"]


def sample(op, key, status=None):
    return media(op, status)["examples"][key]["value"]


def values(item):
    if "example" in item:
        return [item["example"]]
    return [ex["value"] for ex in item.get("examples", {}).values()]


class Contract(unittest.TestCase):
    def test_openapi_and_routing(self):
        for doc in contracts:
            validate(doc)
            self.assertEqual(doc["info"]["version"], "2.0.0-draft.1")
            self.assertEqual(doc["info"]["x-wire-profile"], "igsp-tsada-v1")
            self.assertEqual(set(doc["security"][0]), {"Operator", "SignatureInput", "Signature"})
        self.assertEqual(set(platform["paths"]), {prefix + "wallet"})
        self.assertEqual(set(provider["paths"]), {
            prefix + key for key in ("games", "providers", "sessions", "rounds/{round_id}")
        })
        for doc, op, expected in ((platform, wallet, {"Content-Digest"}),
                                  (provider, sessions, {"Content-Digest", "Idempotency-Key"})):
            params = [doc["components"]["parameters"][p["$ref"].split("/")[-1]] if "$ref" in p else p
                      for p in op["parameters"]]
            self.assertEqual({p["name"] for p in params if p["required"]}, expected)

    def test_shared_definitions(self):
        for key in ("securitySchemes", "schemas", "parameters"):
            a, b = (doc["components"][key] for doc in contracts)
            for name in a.keys() & b.keys():
                self.assertEqual(a[name], b[name], name)

    def test_openapi_examples(self):
        for doc in contracts:
            for path, operations in doc["paths"].items():
                for op in operations.values():
                    for block in [op.get("requestBody", {}), *op["responses"].values()]:
                        for item in block.get("content", {}).values():
                            examples = values(item)
                            self.assertTrue(examples, path)
                            for example in examples:
                                checker(doc, item["schema"]).validate(example)

    @unittest.skipUnless(os.getenv("RGS_SPEC"), "set RGS_SPEC for the external Tsada RGS profile")
    def test_rgs_profile(self):
        rgs = yaml.safe_load(Path(os.environ["RGS_SPEC"]).read_text())
        self.assertTrue(rgs["openapi"].startswith("3.0."))
        self.assertEqual(set(rgs["paths"]), set(provider["paths"]) | set(platform["paths"]))
        for doc in contracts:
            for path, operations in doc["paths"].items():
                for method, op in operations.items():
                    peer = rgs["paths"][path][method]
                    statuses = [s for s in op["responses"] if s.startswith("2")]
                    if method == "post":
                        statuses.append(None)
                    for status in statuses:
                        with self.subTest(path=path, status=status):
                            current, reference = media(op, status), media(peer, status)
                            peer_validator = OAS30Validator({
                                "components": rgs["components"], "allOf": [reference["schema"]]
                            })
                            self.assertTrue(values(reference))
                            for value in values(reference):
                                checker(doc, current["schema"]).validate(value)
                            for value in values(current):
                                peer_validator.validate(value)

    def test_guide_examples(self):
        guide = Path("integration-guide.md").read_text()
        blocks = re.findall(r"\*\*(\w+)\*\*\s+```json\n(.*?)\n```", guide, re.S)
        self.assertEqual(len(blocks), guide.count("```json"))
        examples = {name: json.loads(body) for name, body in blocks}
        for name, value in examples.items():
            doc = provider if name in provider["components"]["schemas"] else platform
            named(doc, name).validate(value)
        for name, op, example in (
            ("DemoSession", sessions, "demo"), ("WalletSession", sessions, "wallet"),
            ("BetRequest", wallet, "bet"), ("BalanceRequest", wallet, "balance"),
            ("WinRequest", wallet, "win"), ("RefundRequest", wallet, "refund"),
        ):
            self.assertEqual(examples[name], sample(op, example))
        for label in ("Balance", "Applied", "Rejected"):
            self.assertEqual(examples[label + "Response"], sample(wallet, label.lower(), "200"))
        for resource, method, status, label in (
            ("sessions", "post", "201", "Launch"), ("rounds/{round_id}", "get", "200", "Round")
        ):
            op = provider["paths"][prefix + resource][method]
            self.assertEqual(examples[label], media(op, status)["example"])

    def test_money_and_round_boundaries(self):
        money, amount, rid = (named(platform, key) for key in ("Money", "Amount", "RoundID"))
        for invalid in (1.25, "01.25", "-1.00", "1.2", "1.250", "1e2", "0", "10000000000.00"):
            self.assertFalse(money.is_valid(invalid), invalid)
        for cents in (0, 1, 99, 100, 900719925473, 900719925474, 900719925475, 999999999999):
            value = f"{cents // 100}.{cents % 100:02}"
            self.assertEqual(money.is_valid(value), cents <= 900719925474)
            self.assertEqual(amount.is_valid(value), 0 < cents <= 900719925474)
        for invalid in ("0", "01", "-1", "round-18", 42, "1" * 20):
            self.assertFalse(rid.is_valid(invalid), invalid)
        for value in ("1", "42", "9223372036854775807", "9223372036854775808", "9999999999999999999"):
            self.assertEqual(rid.is_valid(value), int(value) < 2**63)

    def test_commands_and_receipts(self):
        launch = checker(provider, media(sessions)["schema"])
        demo, real = (sample(sessions, k) for k in ("demo", "wallet"))
        for field in ("player_id", "country", "session_id", "balance", "player_name", "return_url"):
            self.assertFalse(launch.is_valid({**demo, field: "extra"}))
        for field in ("player_id", "session_id", "country", "language", "is_demo", "device"):
            self.assertFalse(launch.is_valid({k: v for k, v in real.items() if k != field}))
        command = checker(platform, media(wallet)["schema"])
        for key in ("bet", "win", "refund"):
            value = sample(wallet, key)
            for extra in ({"finished": True}, {"type": "tip"}, {"amount": 1.25}, {"round_id": "round-18"}):
                self.assertFalse(command.is_valid({**value, **extra}))
            if key != "bet":
                self.assertFalse(command.is_valid({k: v for k, v in value.items() if k != "bet_transaction_id"}))
        receipt = checker(platform, media(wallet, "200")["schema"])
        self.assertFalse(receipt.is_valid({"transaction_id": "legacy", "balance": "4.00"}))
        self.assertFalse(receipt.is_valid({**sample(wallet, "rejected", "200"), "balance": "0.00"}))

    def test_round_consistency(self):
        bet = sample(wallet, "bet")
        start = Decimal(sample(wallet, "balance", "200")["balance"])
        receipt = sample(wallet, "applied", "200")
        self.assertEqual(Decimal(receipt["balance"]), start - Decimal(bet["amount"]))
        self.assertEqual(receipt["transaction_id"], bet["transaction_id"])
        for action in ("win", "refund"):
            credit = sample(wallet, action)
            for key in ("round_id", "player_id", "session_id", "game_id", "currency"):
                self.assertEqual(credit[key], bet[key])
            self.assertNotEqual(credit["transaction_id"], bet["transaction_id"])
            self.assertEqual(credit["bet_transaction_id"], bet["transaction_id"])
        self.assertEqual(sample(wallet, "refund")["amount"], bet["amount"])
        history = media(provider["paths"][prefix + "rounds/{round_id}"]["get"], "200")["example"]
        self.assertEqual(history["status"], "CLOSED")
        self.assertEqual(history["round_id"], bet["round_id"])
        tx, = history["transactions"]
        self.assertEqual(tx["status"], "applied")
        for key in ("transaction_id", "action", "currency", "round_id", "amount"):
            self.assertEqual(tx[key], bet[key])

    def test_catalog(self):
        studios, games = (media(provider["paths"][prefix + path]["get"], "200")["example"]
                          for path in ("providers", "games"))
        for page in (studios, games):
            self.assertEqual(page["meta"]["returned"], len(page["data"]))
            self.assertEqual(page["meta"]["has_more"], page["cursor"]["next"] is not None)
        game = games["data"][0]
        self.assertEqual(game["provider_id"], studios["data"][0]["id"])
        for key in ("demo", "wallet"):
            launch = sample(sessions, key)
            self.assertEqual(launch["game_id"], game["id"])
            self.assertIn(launch["device"], game["devices"])
            self.assertIn(launch["currency"], game["currencies"])
            self.assertNotIn(launch.get("country"), game["restricted_countries"])
        for extra in ({"categories": ["table games"]}, {"rtp": 0.96}, {"provider_id": "BAD CODE"}):
            self.assertFalse(named(provider, "Game").is_valid({**game, **extra}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
