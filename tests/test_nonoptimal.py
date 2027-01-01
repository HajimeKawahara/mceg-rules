from importlib.util import find_spec
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from examples.nonoptimal import prepare
from mceg_rules import check, copy_to


def application():
    spec = check.RULES["nonoptimal"]
    return {
        "status": "conditional",
        "rule": {"sha256": spec.rule},
        "vocabulary": {"sha256": spec.vocabulary},
        "arguments": {"d": "points", "f": "square", "x": "three", "y": "two"},
        "premises": {
            "candidate": {"actual": {"predicate": "Feasible", "args": ["three", "points"]}},
            "witness": {"actual": {"predicate": "Feasible", "args": ["two", "points"]}},
            "better": {"actual": {"predicate": "ScoresLess", "args": ["square", "two", "three"]}},
        },
        "conclusion": {"predicate": "Nonoptimal", "args": ["three", "points", "square"]},
    }


class TestNonoptimal(unittest.TestCase):
    def test_portable_rule(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "proof"
            hashes = copy_to(path, rule="nonoptimal", proof=True)
            self.assertEqual(hashes["rule.json"], check.RULES["nonoptimal"].rule)
            with patch.object(check, "ROOT", path):
                self.assertIn("nonoptimalFromBetterFeasible", check.translate())
                self.assertIn("applicationCheck", check.translate(application()))
                (path / "rule.json").write_bytes(b"{}")
                with self.assertRaises(ValueError):
                    check.translate(application())

    def test_requires_both_points_and_same_score(self):
        for name in ("candidate", "witness", "better"):
            node = application()
            del node["premises"][name]["actual"]
            with self.assertRaises(ValueError):
                check.translate(node)
        node = application()
        node["premises"]["better"]["actual"]["args"][0] = "other_score"
        with self.assertRaises(ValueError):
            check.translate(node)
        node = application()
        node["arguments"]["y"] = "three"
        with self.assertRaises(ValueError):
            check.translate(node)

    @unittest.skipUnless(find_spec("mceg"), "Install MCEG 0.6 to run the study")
    def test_study(self):
        from mceg.study import study_state

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "study"
            prepare(path)
            state = study_state(path / "study.json")
            self.assertTrue(state["complete"])
            node = state["derivations"]["nonoptimal@1"]
            self.assertEqual(check.translate(node), check.translate(application()))

    @unittest.skipUnless(os.getenv("CHECK_LEAN"), "Set CHECK_LEAN=1 in the built Lean project")
    def test_lean_requires_a_strict_improvement_in_the_right_direction(self):
        check.replay(application())
        node = application()
        node["premises"]["better"]["actual"]["args"] = ["square", "three", "two"]
        with self.assertRaises(subprocess.CalledProcessError):
            check.replay(node)
        node = application()
        node["conclusion"]["args"][0] = "two"
        with self.assertRaises(subprocess.CalledProcessError):
            check.replay(node)
        weak = check.translate(rule="nonoptimal").replace("f y < f x", "f y ≤ f x")
        result = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=check.ROOT,
                                input=weak, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("mismatch", result.stdout.lower())
