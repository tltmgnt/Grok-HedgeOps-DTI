import copy
import unittest

from tga_core import SCHEMA
from tga_core.dynamic import compare, replay, temporal_snapshot


class DynamicTests(unittest.TestCase):
    def setUp(self):
        self.before = "2026-01-01T00:00:00Z"
        self.after = "2026-01-02T00:00:00Z"
        self.model = {"schema": SCHEMA, "goal": "T", "claims": {
            "A": {"state": "established_external", "routes": []},
            "B": {"state": "established_external", "routes": []},
            "C": {"state": "derived", "routes": [["A"]]},
            "T": {"state": "derived", "routes": [["C"], ["B"]]},
            "U": {"state": "derived", "routes": [["B"]]}}, "evidence": {
            k: {"sha256": k.lower() * 64, "source": "synthetic", "known_at": self.before,
                "expires_at": "2026-01-03T00:00:00Z"} for k in ("A", "B")}}
        self.event = {"claim": "A", "evidence_sha256": "a" * 64,
                      "known_at": self.after, "kind": "REVOKED"}

    def test_revocation_and_alternative(self):
        report = compare(self.model, [self.event], self.before, self.after)["report"]
        self.assertEqual(report["changed_premises"], ["A"])
        self.assertEqual(report["reevaluated_claims"], ["A", "C", "T"])
        self.assertEqual(report["newly_unsupported"], ["A", "C"])
        self.assertTrue(report["goal_supported_after"])
        self.assertFalse(report["execution_authorized"])

    def test_contradiction_and_expiry(self):
        event = dict(self.event, kind="CONTRADICTED")
        self.model["evidence"]["B"]["expires_at"] = self.after
        report = compare(self.model, [event], self.before, self.after)["report"]
        self.assertFalse(report["goal_supported_after"])
        self.assertEqual(report["newly_unsupported"], ["A", "B", "C", "T", "U"])

    def test_no_lookahead_and_no_mutation(self):
        original = copy.deepcopy(self.model)
        self.assertEqual(temporal_snapshot(self.model, [self.event], self.before),
                         temporal_snapshot(self.model, [], self.before))
        temporal_snapshot(self.model, [self.event], self.after)
        self.assertEqual(self.model, original)

    def test_invalid_events_and_time(self):
        for event in (dict(self.event, evidence_sha256="b" * 64),
                      dict(self.event, claim="unknown"), dict(self.event, kind="RESTORE"),
                      dict(self.event, known_at="2025-12-31T00:00:00Z")):
            with self.subTest(event=event), self.assertRaises(ValueError):
                temporal_snapshot(self.model, [event], self.after)
        with self.assertRaises(ValueError):
            temporal_snapshot(self.model, [self.event, self.event], self.after)
        with self.assertRaises(ValueError):
            compare(self.model, [], self.after, self.before)

    def test_replay_and_tampering(self):
        second = dict(self.event, claim="B", evidence_sha256="b" * 64)
        packet = compare(self.model, [self.event, second], self.before, self.after)
        self.assertTrue(replay(self.model, [second, self.event], self.before, self.after, packet))
        packet["report"]["goal_supported_after"] = True
        with self.assertRaises(ValueError):
            replay(self.model, [self.event, second], self.before, self.after, packet)

    def test_newly_available_and_unchanged(self):
        self.model["evidence"]["A"]["known_at"] = self.after
        report = compare(self.model, [], self.before, self.after)["report"]
        self.assertEqual(report["newly_supported"], ["A", "C"])
        report = compare(self.model, [], self.after, "2026-01-02T01:00:00Z")["report"]
        self.assertEqual(report["reevaluated_claims"], [])


if __name__ == "__main__":
    unittest.main()
