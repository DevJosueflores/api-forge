import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from api_forge.connectors import SQLiteConnector
from api_forge.credits import CreditLedger
from api_forge.starter import create_starter_database
from api_forge.errors import BadRequest, Conflict
from api_forge.server import make_server


def evidence(key):
    return {
        "origin": "verified_savings",
        "evidence_id": f"receipt-{key}",
        "rule": "completed local task avoided provider cost",
        "idempotency_key": key,
    }


class CreditLedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "credits.jsonl"
        self.ledger = CreditLedger(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_earn_spend_balance_history_and_verify(self):
        self.ledger.earn("cloud-a", 100, "local task saved provider budget", task="scan", **evidence("e1"))
        self.ledger.earn("local", 50, "offline connector completed task", **evidence("e2"))
        spent = self.ledger.spend("cloud-a", 30, "estimated routed task cost", task="summarize")
        self.assertEqual(spent.balance_after, 70)
        self.assertEqual(self.ledger.balances(), {"cloud-a": 70, "local": 50})
        self.assertEqual([e.kind for e in self.ledger.history(account="cloud-a")], ["earn", "spend"])
        self.assertTrue(self.ledger.verify()["valid"])
        # Reloading proves the append-only file and hash chain are durable.
        self.assertEqual(CreditLedger(self.path).balance("cloud-a"), 70)

    def test_rejects_overdraw_and_invalid_amounts(self):
        self.ledger.earn("cloud-a", 5, "seed budget", **evidence("e3"))
        with self.assertRaises(Conflict):
            self.ledger.spend("cloud-a", 6, "too expensive")
        with self.assertRaises(BadRequest):
            self.ledger.earn("cloud-a", 0, "zero", **evidence("e4"))
        with self.assertRaises(BadRequest):
            self.ledger.earn("bad account", 1, "invalid", **evidence("e5"))

    def test_earn_requires_evidence_and_idempotency(self):
        with self.assertRaises(BadRequest):
            self.ledger.earn("cloud-a", 10, "no evidence")
        self.ledger.earn("cloud-a", 10, "real event", **evidence("dup"))
        with self.assertRaises(Conflict):
            self.ledger.earn("cloud-a", 10, "same event again", **evidence("dup"))

    def test_tampering_is_detected(self):
        self.ledger.earn("cloud-a", 10, "seed", **evidence("e6"))
        lines = self.path.read_text(encoding="utf-8").splitlines()
        entry = json.loads(lines[0])
        entry["amount"] = 999
        self.path.write_text(json.dumps(entry) + "\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            CreditLedger(self.path)

    def test_route_picks_cheapest_affordable_and_alerts_low(self):
        self.ledger.earn("expensive", 100, "budget", **evidence("e7"))
        self.ledger.earn("cheap", 20, "budget", **evidence("e8"))
        self.ledger.earn("empty", 1, "budget", **evidence("e9"))
        result = self.ledger.route([
            {"account": "expensive", "cost": 40, "threshold": 10},
            {"account": "cheap", "cost": 5, "threshold": 25},
            {"account": "empty", "cost": 5, "threshold": 0},
        ])
        self.assertEqual(result["selected"], "cheap")
        alert_accounts = {item["account"] for item in result["alerts"]}
        self.assertEqual(alert_accounts, {"cheap", "empty"})

    def test_credit_http_endpoints(self):
        db = create_starter_database(Path(self.tmp.name) / "starter.db")
        server = make_server(
            SQLiteConnector(db), "127.0.0.1", 0, credit_ledger=self.ledger
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            def request(path, method="GET", payload=None):
                data = None if payload is None else json.dumps(payload).encode()
                req = urllib.request.Request(
                    base + path, data=data, method=method,
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=5) as response:
                    return response.status, json.loads(response.read().decode())

            status, entry = request("/credits/entries", "POST", {
                "account": "cloud-a", "kind": "earn", "amount": 25,
                "reason": "connector saved budget", "task": "scan",
                **evidence("http-1"),
            })
            self.assertEqual(status, 201)
            self.assertEqual(entry["balance_after"], 25)
            status, balances = request("/credits?threshold=30")
            self.assertEqual(balances["balances"], {"cloud-a": 25})
            self.assertEqual(balances["alerts"][0]["account"], "cloud-a")
            status, spec = request("/openapi.json")
            self.assertIn("/credits/route", spec["paths"])
            status, routed = request("/credits/route", "POST", {
                "candidates": [{"account": "cloud-a", "cost": 10}]
            })
            self.assertEqual(routed["selected"], "cloud-a")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
