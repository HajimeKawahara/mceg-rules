import os
from fractions import Fraction
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from examples.lower_bound import check_numbers
from mceg_rules import check, copy_to


def application():
    spec = check.RULES["lower-bound"]
    return {
        "status": "conditional",
        "rule": {"sha256": spec.rule},
        "vocabulary": {"sha256": spec.vocabulary},
        "arguments": {"d": "interval", "f": "worst", "l": "half_span", "t": "cutoff"},
        "premises": {
            "bound": {"actual": {"predicate": "LowerBoundOn", "args": ["interval", "worst", "half_span"]}},
            "gap": {"actual": {"predicate": "StrictlyAbove", "args": ["half_span", "cutoff"]}},
        },
        "conclusion": {"predicate": "NoFeasibleAtOrBelow", "args": ["interval", "worst", "cutoff"]},
    }


class TestLowerBound(unittest.TestCase):
    def test_cutoff_equal_to_lower_bound_allows_a_fit(self):
        lower = check_numbers()
        x = Fraction(5, 2)
        self.assertGreater(lower, 2)
        self.assertLessEqual(max(abs(x), abs(x - 5)), lower)

    def test_copy_and_pins(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "proof"
            with self.assertRaises(ValueError):
                copy_to(folder, rule="unknown")
            self.assertFalse(folder.exists())
            hashes = copy_to(folder, rule="lower-bound", proof=True)
            spec = check.RULES["lower-bound"]
            self.assertEqual(hashes["rule.json"], spec.rule)
            self.assertEqual(hashes["vocabulary.json"], spec.vocabulary)
            with self.assertRaises(FileExistsError):
                copy_to(folder, rule="two-witnesses")
            with patch.object(check, "ROOT", folder):
                self.assertIn(spec.theorem, check.translate())
                self.assertIn("applicationCheck", check.translate(application()))
                with self.assertRaises(ValueError):
                    check.translate(rule="two-witnesses")
                (folder / "vocabulary.json").write_bytes(b"{}")
                with self.assertRaises(ValueError):
                    check.translate(application())

    def test_reject_mismatched_application(self):
        with self.assertRaises(ValueError):
            check.translate(application(), rule="two-witnesses")
        node = application()
        node["vocabulary"]["sha256"] = check.VOCAB
        with self.assertRaises(ValueError):
            check.translate(node)
        node = application()
        node["status"] = "unresolved"
        with self.assertRaises(ValueError):
            check.translate(node)
        node = application()
        del node["premises"]["bound"]["actual"]
        with self.assertRaises(ValueError):
            check.translate(node)
        node = application()
        node["arguments"]["t"] = "half_span"
        with self.assertRaises(ValueError):
            check.translate(node)
        node = application()
        node["premises"]["bound"]["actual"]["args"][1] = "other_score"
        with self.assertRaises(ValueError):
            check.translate(node)

    @unittest.skipUnless(os.getenv("CHECK_LEAN"), "Set CHECK_LEAN=1 in the built Lean project")
    def test_lean_rejects_changed_gap_and_target(self):
        check.replay(application())
        node = application()
        node["premises"]["gap"]["actual"]["args"].reverse()
        with self.assertRaises(subprocess.CalledProcessError):
            check.replay(node)
        node = application()
        node["conclusion"]["args"][-1] = "half_span"
        with self.assertRaises(subprocess.CalledProcessError):
            check.replay(node)
        weakened = check.translate(rule="lower-bound").replace("t < l", "t ≤ l")
        process = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=check.ROOT,
                                 input=weakened, text=True, capture_output=True)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("mismatch", process.stdout.lower())
