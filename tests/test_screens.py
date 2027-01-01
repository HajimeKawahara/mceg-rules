from hashlib import sha256
from importlib.util import find_spec
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from examples.screens import CASES, atom, prepare
from mceg_rules import check, copy_to


def application(key):
    args, facts, target = CASES[key]
    spec = check.RULES[key]
    return dict(status="conditional", arguments=args.copy(), rule=dict(sha256=spec.rule),
                vocabulary=dict(sha256=spec.vocabulary), conclusion=atom(target),
                premises={k: dict(actual=atom(v)) for k, v in facts.items()})


class TestScreens(unittest.TestCase):
    def test_portable_translation_and_pins(self):
        for key in CASES:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / key
                hashes = copy_to(path, rule=key, proof=True)
                self.assertEqual(check.RULES[key].rule, hashes["rule.json"])
                expected = check.translate(application(key))
                with patch.object(check, "ROOT", path):
                    self.assertEqual(check.translate(application(key)), expected)
                    self.assertIn(check.RULES[key].theorem, check.translate())
                    (path / "rule.json").write_bytes(b"{}")
                    with self.assertRaises(ValueError):
                        check.translate(application(key))
        for key, alias, other in [("counterexample", "p", "q"), ("unique-minimizer", "l", "u")]:
            node = application(key)
            node["arguments"][alias] = node["arguments"][other]
            with self.assertRaises(ValueError):
                check.translate(node)

    @unittest.skipUnless(find_spec("mceg"), "Install MCEG 0.6 for the end-to-end checks")
    def test_missing_premises_and_changed_claims(self):
        from mceg.study import study_state

        for key, required, wrong in [
            ("counterexample", "failure", "Nonimplication both direct proxy"),
            ("unique-minimizer", "others", "Feasible red both"),
            ("subset", "inclusion", "NoFeasibleAtOrBelow both score two"),
        ]:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as temp:
                root = Path(temp) / "study"
                prepare(root)
                path = root / "study.json"
                data = json.loads(path.read_bytes())
                ref = next(d for d in data["goals"][0]["derivations"] if d["id"] == key.replace("-", "_"))
                app = root / ref["source"]
                original = app.read_bytes()

                def update(node):
                    app.write_text(json.dumps(node))
                    ref["sha256"] = sha256(app.read_bytes()).hexdigest()
                    path.write_text(json.dumps(data))
                    return study_state(path)

                state = study_state(path)
                self.assertTrue(state["complete"])
                label = ref["id"] + "@1"
                self.assertEqual(check.translate(state["derivations"][label]), check.translate(application(key)))
                node = json.loads(original)
                del node["premises"][required]
                self.assertEqual(update(node)["derivations"][label]["status"], "unresolved")
                node = json.loads(original)
                node["conclusion"] = atom(wrong)
                self.assertEqual(update(node)["derivations"][label]["status"], "invalid")

    @unittest.skipUnless(os.getenv("CHECK_LEAN"), "Set CHECK_LEAN=1 in the built Lean project")
    def test_lean_rejects_reversed_or_incomplete_arguments(self):
        for key, premise, mutation in [
            ("counterexample", "holds", "Satisfies red direct"),
            ("unique-minimizer", "gap", "StrictlyBelow five four"),
            ("subset", "inclusion", "Subset both restricted"),
        ]:
            with self.subTest(key=key):
                node = application(key)
                check.replay(node)
                node["premises"][premise]["actual"] = atom(mutation)
                with self.assertRaises(subprocess.CalledProcessError):
                    check.replay(node)
