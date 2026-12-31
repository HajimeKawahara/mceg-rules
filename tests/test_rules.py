import json
import os
from fractions import Fraction
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from mceg_rules import check, copy_to


def example():
    return json.loads(Path("examples/application.json").read_bytes())


class TestRules(unittest.TestCase):
    def test_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "rules"
            hashes = copy_to(folder, proof=True)
            self.assertEqual(hashes["rule.json"], check.RULE)
            self.assertEqual(hashes["vocabulary.json"], check.VOCAB)
            with self.assertRaises(FileExistsError):
                copy_to(folder)
            with patch.object(check, "ROOT", folder):
                check.translate(example())
                (folder / "rule.json").write_bytes(b"{}")
                with self.assertRaises(ValueError):
                    check.translate()

    def test_synthetic(self):
        target, tolerance = Fraction("0.34"), Fraction("0.02")
        for prediction in [Fraction(1, 3), target]:
            self.assertLessEqual(abs(target - prediction), tolerance)
        self.assertNotEqual(0**2, target)
        self.assertIn("applicationCheck", check.translate(example()))

    def test_bad_arguments(self):
        node = example()
        node["arguments"]["b"] = "quadratic"
        with self.assertRaises(ValueError):
            check.translate(node)
        node = example()
        node["conclusion"]["args"] = ["quadratic"]
        with self.assertRaises(ValueError):
            check.translate(node)

    @unittest.skipUnless(os.getenv("CHECK_LEAN"), "Set CHECK_LEAN=1 in the built Lean project")
    def test_check_and_mutations(self):
        node = example()
        check.replay(node)
        node["premises"]["right"]["actual"]["args"][0] = "quadratic"
        with self.assertRaises(subprocess.CalledProcessError):
            check.replay(node)
        changed = check.translate().replace("Set.Nontrivial s", "s.Subsingleton")
        process = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=check.ROOT,
                                 input=changed, text=True, capture_output=True)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("mismatch", process.stdout.lower())
