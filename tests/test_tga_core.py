import copy
import unittest
from tga_core import SCHEMA, snapshot


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.model = {"schema": SCHEMA, "goal": "T", "claims": {
            "A": {"state": "established_external", "routes": []},
            "B": {"state": "open", "routes": []},
            "T": {"state": "derived", "routes": [["A"], ["B"]]}},
            "evidence": {"A": {"sha256": "a" * 64, "source": "synthetic",
                                "known_at": "2026-01-01T00:00:00Z", "expires_at": "2026-01-02T00:00:00Z"}}}
        self.now = "2026-01-01T00:00:00Z"

    def test_active_and_expired(self):
        active = snapshot(self.model, self.now)["snapshot"]
        self.assertEqual(active["mathos_model"]["claims"]["A"]["state"], "established_external")
        self.assertFalse(active["provenance_authenticated"])
        stale = snapshot(self.model, "2026-01-02T00:00:00Z")["snapshot"]
        self.assertEqual(stale["unavailable_evidence"], {"A": "EXPIRED"})
        self.assertEqual(stale["affected_claims"], ["A", "T"])
        self.assertEqual(stale["mathos_model"]["claims"]["T"]["routes"], [["A"], ["B"]])
        self.assertEqual(stale["mathos_model"]["claims"]["A"]["state"], "open")
        self.assertFalse(stale["execution_authorized"])

    def test_future_and_missing(self):
        self.assertEqual(snapshot(self.model, "2025-12-31T23:59:59Z")["snapshot"]["unavailable_evidence"], {"A": "NOT_YET_KNOWN"})
        self.model["evidence"] = {}
        self.assertEqual(snapshot(self.model, self.now)["snapshot"]["unavailable_evidence"], {"A": "MISSING_EVIDENCE"})

    def test_fingerprint_and_no_mutation(self):
        before = copy.deepcopy(self.model)
        first = snapshot(self.model, self.now)
        self.assertEqual(first, snapshot(self.model, "2025-12-31T16:00:00-08:00"))
        self.assertEqual(before, self.model)
        self.model["evidence"]["A"]["source"] = "changed"
        self.assertNotEqual(first["sha256"], snapshot(self.model, self.now)["sha256"])

    def test_malformed_inputs(self):
        for mutation in (lambda m: m["claims"]["T"].update(routes=[["T"]]),
                         lambda m: m["claims"]["T"].update(routes=[["unknown"]]),
                         lambda m: m["claims"]["T"].update(routes=[["A", "A"]]),
                         lambda m: m["evidence"]["A"].update(sha256="bad"),
                         lambda m: m["evidence"]["A"].update(expires_at=self.now),
                         lambda m: m["evidence"].update(B=m["evidence"]["A"])):
            with self.subTest(mutation=mutation):
                model = copy.deepcopy(self.model)
                mutation(model)
                with self.assertRaises(ValueError):
                    snapshot(model, self.now)
        with self.assertRaises(ValueError):
            snapshot(self.model, "2026-01-01")

    def test_budget(self):
        self.model["claims"].update({f"extra{i}": {"state": "open", "routes": []} for i in range(10)})
        with self.assertRaises(ValueError):
            snapshot(self.model, self.now)


if __name__ == "__main__":
    unittest.main()
