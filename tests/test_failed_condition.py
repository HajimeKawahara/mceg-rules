from hashlib import sha256
from importlib.util import find_spec
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from examples.failed_condition import prepare
from mceg_rules import check, copy_to


def application():
    spec = check.RULES["failed-condition"]
    return {
        "status": "conditional",
        "rule": {"sha256": spec.rule},
        "vocabulary": {"sha256": spec.vocabulary},
        "arguments": {"x": "trial", "e": "advance", "c": "minimum"},
        "premises": {
            "necessary": {"actual": {"predicate": "Requires", "args": ["advance", "minimum"]}},
            "failure": {"actual": {"predicate": "Fails", "args": ["trial", "minimum"]}},
        },
        "conclusion": {"predicate": "Ineligible", "args": ["trial", "advance"]},
    }


class TestFailedCondition(unittest.TestCase):
    def test_pinned_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "proof"
            hashes = copy_to(path, rule="failed-condition", proof=True)
            self.assertEqual(hashes["rule.json"], check.RULES["failed-condition"].rule)
            with patch.object(check, "ROOT", path):
                self.assertIn("ineligibleFromFailedCondition", check.translate())
                self.assertIn("applicationCheck", check.translate(application()))
                (path / "vocabulary.json").write_bytes(b"{}")
                with self.assertRaises(ValueError):
                    check.translate(application())

    def test_reject_unknown_or_mismatched_failure(self):
        for replacement in (None, {"predicate": "Fails", "args": ["other", "minimum"]},
                            {"predicate": "Fails", "args": ["trial", "advance"]}):
            node = application()
            node["premises"]["failure"] = {} if replacement is None else {"actual": replacement}
            with self.assertRaises(ValueError):
                check.translate(node)

    @unittest.skipUnless(find_spec("mceg"), "Install MCEG 0.6 to run the study")
    def test_missing_evidence_is_unresolved(self):
        from mceg.study import study_state

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "screen"
            prepare(path)
            study = path / "study.json"
            state = study_state(study)
            node = state["derivations"]["ineligible@1"]
            self.assertTrue(state["complete"])
            self.assertEqual(len(node["assumptions"]), 1)
            self.assertIn("applicationCheck", check.translate(node))
            derivation = path / "derivation.json"
            data = json.loads(derivation.read_bytes())
            del data["premises"]["failure"]
            derivation.write_text(json.dumps(data))
            data = json.loads(study.read_bytes())
            ref = data["goals"][0]["derivations"][0]
            ref["sha256"] = sha256(derivation.read_bytes()).hexdigest()
            study.write_text(json.dumps(data))
            state = study_state(study)
            self.assertFalse(state["invalid"])
            self.assertFalse(state["complete"])
            self.assertEqual(state["derivations"]["ineligible@1"]["status"], "unresolved")

    @unittest.skipUnless(os.getenv("CHECK_LEAN"), "Set CHECK_LEAN=1 in the built Lean project")
    def test_lean_rejects_changed_premise_and_conclusion(self):
        check.replay(application())
        node = application()
        node["premises"]["failure"]["actual"] = node["conclusion"]
        with self.assertRaises(subprocess.CalledProcessError):
            check.replay(node)
        node = application()
        node["conclusion"] = node["premises"]["failure"]["actual"]
        with self.assertRaises(subprocess.CalledProcessError):
            check.replay(node)
