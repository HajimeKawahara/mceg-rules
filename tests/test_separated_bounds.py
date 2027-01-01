from hashlib import sha256
from importlib.util import find_spec
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from examples.nonoptimal import prepare
from mceg_rules import check, copy_to


def application(upper="five", lower="eight"):
    spec = check.RULES["separated-bounds"]
    return {
        "status": "conditional",
        "rule": {"sha256": spec.rule},
        "vocabulary": {"sha256": spec.vocabulary},
        "arguments": {"a": "four", "u": upper, "l": lower, "b": "nine"},
        "premises": {
            "upper": {"actual": {"predicate": "AtMost", "args": ["four", upper]}},
            "gap": {"actual": {"predicate": "StrictlyBelow", "args": [upper, lower]}},
            "lower": {"actual": {"predicate": "AtMost", "args": [lower, "nine"]}},
        },
        "conclusion": {"predicate": "StrictlyBelow", "args": ["four", "nine"]},
    }


class TestSeparatedBounds(unittest.TestCase):
    def test_portable_rules_share_one_vocabulary(self):
        with tempfile.TemporaryDirectory() as temp:
            for key in ("separated-bounds", "nonoptimal-values"):
                path = Path(temp) / key
                hashes = copy_to(path, rule=key, proof=True)
                self.assertEqual(hashes["vocabulary.json"], check.RULES["separated-bounds"].vocabulary)
                with patch.object(check, "ROOT", path):
                    self.assertIn(check.RULES[key].theorem, check.translate())
                    (path / "vocabulary.json").write_bytes(b"{}")
                    with self.assertRaises(ValueError):
                        check.translate()

    def test_requires_distinct_gap_and_all_three_premises(self):
        for upper, lower in (("five", "five"), ("five", "four"), ("nine", "eight")):
            with self.assertRaises(ValueError):
                check.translate(application(upper, lower))
        for key in ("upper", "gap", "lower"):
            node = application()
            del node["premises"][key]["actual"]
            with self.assertRaises(ValueError):
                check.translate(node)

    @unittest.skipUnless(find_spec("mceg"), "Install MCEG 0.6 to run the study")
    def test_nonoptimal_depends_on_the_comparison(self):
        from mceg.study import study_state

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "study"
            prepare(path, bounds=True)
            state = study_state(path / "study.json")
            self.assertTrue(state["complete"])
            nodes = state["derivations"]
            self.assertEqual(check.translate(nodes["order@1"]), check.translate(application()))
            self.assertIn("nonoptimalFromScoreValues", check.translate(nodes["nonoptimal@1"]))

            def update(name, edit):
                file = path / name
                data = json.loads(file.read_bytes())
                edit(data)
                file.write_text(json.dumps(data))
                return sha256(file.read_bytes()).hexdigest()

            order = update("order.json", lambda d: d["premises"].pop("gap"))
            result = update("derivation.json", lambda d: d["premises"]["better"]["derivation"].update(sha256=order))
            update("study.json", lambda d: d["goals"][0]["derivations"][0].update(sha256=result))
            state = study_state(path / "study.json")
            self.assertFalse(state["invalid"])
            self.assertFalse(state["complete"])
            for key in ("order@1", "nonoptimal@1"):
                self.assertEqual(state["derivations"][key]["status"], "unresolved")

    @unittest.skipUnless(os.getenv("CHECK_LEAN"), "Set CHECK_LEAN=1 in the built Lean project")
    def test_lean_allows_exact_bounds_and_requires_strict_order(self):
        check.replay(application())
        check.replay(application("four", "nine"))
        node = application()
        node["premises"]["gap"]["actual"]["predicate"] = "AtMost"
        with self.assertRaises(subprocess.CalledProcessError):
            check.replay(node)
        node = application()
        node["conclusion"]["args"].reverse()
        with self.assertRaises(subprocess.CalledProcessError):
            check.replay(node)
