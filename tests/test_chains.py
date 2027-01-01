from hashlib import sha256
from importlib.util import find_spec
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from examples.screens import CHAINS, prepare
from mceg_rules import check, copy_to


class TestDeclarations(unittest.TestCase):
    def test_explicit_revisions_keep_the_original_rule_signatures(self):
        for key in {step[0] for step in CHAINS.values()}:
            with self.subTest(rule=key), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "copy"
                hashes = copy_to(path, rule=key, proof=True)
                group = check.FEASIBILITY if key in {"lower-bound@2", "subset@2"} else check.BOUNDED_SCORES
                self.assertEqual(hashes["vocabulary.json"], group)
                spec = check.select(key)
                with patch.object(check, "ROOT", path):
                    self.assertIn(spec.theorem, check.translate())
                if "@" in key:
                    original, revision = key.split("@")
                    old = check.select(original)
                    rule = check.read(old.filename("rule.json"), old.rule)
                    rule.update(revision=revision, vocabulary_sha256=group)
                    self.assertEqual(json.loads((path / "rule.json").read_bytes()), rule)

    @unittest.skipUnless(os.getenv("CHECK_LEAN"), "Build the Lean project and set CHECK_LEAN=1")
    def test_compositions_and_reversed_cutoff(self):
        source = Path(__file__).with_name("Chains.lean").resolve()
        output = subprocess.check_output(["lake", "env", "lean", str(source)], cwd=check.ROOT, text=True)
        for name in ("excludeSubset", "compareMinimum", "rejectByLimit"):
            self.assertIn(f"'{name}' does not depend on any axioms", output.splitlines())
        program = check.translate(rule="exceeded-limit")
        self.assertIn("t < a", program)
        result = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=check.ROOT,
                                input=program.replace("t < a", "a < t"), capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)


@unittest.skipUnless(find_spec("mceg"), "Install MCEG 0.6 for the Study checks")
class TestChains(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "study"
        prepare(self.root, chains=True)

    def state(self):
        from mceg.study import study_state
        return study_state(self.root / "study.json")

    def update(self, path, edit):
        file = self.root / path
        data = json.loads(file.read_bytes())
        edit(data)
        file.write_text(json.dumps(data))
        return sha256(file.read_bytes()).hexdigest()

    def repin(self, name, edit):
        digest = self.update(name + "/application.json", edit)
        def select(study):
            ref = next(r for r in study["goals"][0]["derivations"] if r["id"] == name)
            ref["sha256"] = digest
        self.update("study.json", select)

    def test_prior_results_and_inherited_assumptions(self):
        state = self.state()
        self.assertTrue(state["complete"], state["invalid"])
        nodes = state["derivations"]
        self.assertEqual(set(nodes), {name + "@1" for name in CHAINS})
        for name, (key, _, _, prior, _) in CHAINS.items():
            node = nodes[name + "@1"]
            self.assertIn(check.select(key).theorem, check.translate(node))
            for label, parent in prior.items():
                upstream = nodes[parent + "@1"]
                self.assertEqual(node["premises"][label]["actual"], upstream["conclusion"])
                self.assertEqual(node["scope"], upstream["scope"])
                self.assertTrue(set(upstream["assumptions"]) <= set(node["assumptions"]))

    def test_missing_necessity_keeps_the_comparison(self):
        digest = self.update("failure/application.json", lambda d: d["premises"].pop("limit"))
        self.repin("ineligible", lambda d: d["premises"]["failure"]["derivation"].update(sha256=digest))
        state = self.state()
        self.assertFalse(state["invalid"])
        self.assertFalse(state["complete"])
        nodes = state["derivations"]
        self.assertEqual(nodes["threshold@1"]["status"], "conditional")
        for name in ("failure@1", "ineligible@1"):
            self.assertEqual(nodes[name]["status"], "unresolved")

    def test_changed_cutoff_cannot_inherit_exclusion(self):
        self.repin("restriction", lambda d: d["arguments"].update(t="three"))
        state = self.state()
        self.assertTrue(state["invalid"])
        self.assertEqual(state["derivations"]["restriction@1"]["premises"]["excluded"]["status"], "invalid")

    def test_same_atoms_under_a_different_protocol_do_not_link(self):
        scope = json.loads((self.root / "whole/scope.json").read_bytes())
        scope.update(id="other", protocol="Use a different data selection.")
        data = json.dumps(scope).encode()
        (self.root / "other.json").write_bytes(data)
        digest = sha256(data).hexdigest()
        def change(node):
            node["scope"].update(id="other", source="other.json", sha256=digest)
            pin = node["premises"]["inclusion"]["binding"]
            pin["sha256"] = self.update(pin["source"], lambda b: b.update(scope_sha256=digest))
        self.repin("restriction", change)
        row = self.state()["derivations"]["restriction@1"]["premises"]["excluded"]
        self.assertEqual(row["reason"], "Upstream scope mismatch")
