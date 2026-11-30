"""Manual static customer demonstration tests."""
import os
from pathlib import Path
import sys
import unittest
from html.parser import HTMLParser
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import customer_demo as demo


class BoundaryTests(unittest.TestCase):
    def test_failed_replay_blocks_output(self):
        with patch.object(demo.review, "build", return_value={}), patch.object(demo.review, "replay", return_value=False):
            with self.assertRaisesRegex(ValueError, "Review replay failed"):
                demo.build(Path("unused"))

    def test_failed_scope_replay_blocks_output(self):
        with patch.object(demo.review, "build", return_value={}), patch.object(demo.review, "replay", return_value=True), patch.object(demo.scope, "replay", return_value=False):
            with self.assertRaisesRegex(ValueError, "Scenario replay failed"):
                demo.build(Path("unused"))


@unittest.skipUnless(os.environ.get("MATHOS_CHECKOUT"), "Set MATHOS_CHECKOUT")
class NativeDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["MATHOS_CHECKOUT"])
        cls.page = demo.build(cls.root)

    def test_observed_controls_and_scope(self):
        for value in ("6 finite cases", "6 negative controls", "5 advisory controls", "8,192 assignments", "0 gates closed", "All 13 actual commercial gates remain open", "$750.00 proposed price", "Customer acceptance (pending)"):
            self.assertIn(value, self.page)
        self.assertEqual(self.page.count("<td>PASS</td>"), 5)

    def test_reproducible_and_evidence_bound(self):
        self.assertEqual(self.page, demo.build(self.root))
        self.assertIn(demo.review.build(self.root)["sha256"], self.page)
        self.assertIn(demo.scope.build(demo.scope.DEFAULT)["sha256"], self.page)

    def test_no_active_or_external_content(self):
        class Parser(HTMLParser):
            def handle_starttag(self, tag, attrs):
                self.outer.assertNotIn(tag, {"script", "iframe", "form", "input", "link", "object", "embed"})
                for name, value in attrs:
                    self.outer.assertFalse(name.startswith("on"))
                    self.outer.assertNotIn(name, {"src", "href", "action"})
        parser = Parser()
        parser.outer = self
        parser.feed(self.page)
        self.assertIn("default-src 'none'", self.page)

    def test_false_control_blocks_demo(self):
        evidence = demo.review.build(self.root)
        evidence["report"]["pilot"]["report"]["mathos_demo"]["report"]["positive_cases"][0]["match"] = False
        # Stub replay only to isolate the additional presentation-layer guard.
        with patch.object(demo.review, "build", return_value=evidence), patch.object(demo.review, "replay", return_value=True):
            with self.assertRaisesRegex(ValueError, "Synthetic demo acceptance check failed"):
                demo.build(self.root)


if __name__ == "__main__":
    unittest.main()
