"""Build a synthetic MCEG 0.6 study with one explicit protocol assumption."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

# The exercise concerns a fixed count, without population-level inference.
OUTCOMES = (True, True, False, True, True, False, True, True, True, False)
PROTOCOL = "Eligibility for the next stage requires at least eight successes in ten fixed checks."
CLAIM = "This candidate has seven successes in ten checks and falls short of eight."


def prepare(root):
    from mceg.dependencies import review_digest
    from mceg.validator import load_contract
    from mceg_rules import copy_to

    if len(OUTCOMES) != 10 or sum(OUTCOMES) != 7:
        raise ValueError("Recheck the synthetic claim")
    root = Path(root)
    hashes = copy_to(root, rule="failed-condition")
    shutil.copyfile(__file__, root / "failed_condition.py")

    def pin(name):
        return dict(source=name, sha256=sha256((root / name).read_bytes()).hexdigest())

    def write(name, data):
        (root / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return pin(name)

    script = pin("failed_condition.py")
    domain = "Candidate runs of the same ten synthetic checks."
    scope = write("scope.json", dict(
        format="mceg-inference-scope-v1", id="screen", revision="1",
        vocabulary_sha256=hashes["vocabulary.json"], domain=domain,
        equality="Identity of the run and protocol.", protocol=PROTOCOL, inputs=[script],
        objects=dict(trial=dict(sort="Candidate", definition="The run recorded in OUTCOMES."),
                     advance=dict(sort="Eligibility", definition="Eligible for the next stage."),
                     minimum=dict(sort="Condition", definition="At least eight of the ten checks succeeded."))))
    necessary = write("necessary.json", dict(
        format="mceg-assumption-v1", scope_sha256=scope["sha256"],
        atom=dict(predicate="Requires", args=["advance", "minimum"]), reason=PROTOCOL))
    method = dict(id="count", revision="1")
    failure = write("failure.json", dict(
        format="mceg-premise-v1", scope_sha256=scope["sha256"],
        atom=dict(predicate="Fails", args=["trial", "minimum"]), reason=CLAIM,
        assessment="count_review", claim="shortfall@1", subject="run", context="fixed",
        method=method, evidence="tally"))

    # Review the measured shortfall separately from the protocol implication.
    impl = dict(repository="local:example", revision="1", entry_points=[script["source"]])
    record = write("run.json", dict(
        schema_version="0.6", model=dict(id="run", name="Synthetic checks", description=domain, implementation=impl),
        subjects=[dict(id="run", implementation=impl, selected_files={script["source"]: script["sha256"]})],
        contexts=[dict(id="fixed", scope=PROTOCOL)],
        domains=[dict(kind="numerical_evaluation", status="documented", description=domain,
                      conditions=[PROTOCOL], evidence=["tally"])],
        assumptions=[dict(statement="Every check has equal weight.", evidence=["tally"])],
        limitations=[dict(statement="The count describes this run only.", evidence=["tally"])],
        claims=[dict(id="shortfall", revision="1", kind="numerical_verification", scope=domain, statement=CLAIM)],
        evidence=[dict(id="tally", kind="numerical_test", result="passed", subject="run", context="fixed",
                       scope=domain, summary=CLAIM, sources=[script["source"], failure["source"]],
                       artifacts=[script, failure], provenance=dict(
                           role="primary", location=script["source"], inspection="inspected", note=CLAIM))],
        assessments=[dict(id="count_review", kind="evidence_support", origin="reviewed", subject="run",
                          context="fixed", claim="shortfall", claim_revision="1", evidence=["tally"],
                          method=dict(**method, description="Count the true entries and compare with eight."),
                          status="supported", reasons=[CLAIM])]))
    model = load_contract(root / "run.json")
    review = dict(kind="review", contract="run.json", contract_sha256=record["sha256"],
                  assessment="count_review", assessment_sha256=review_digest(model, "assessment", "count_review"),
                  digest_profile="mceg-json-v1", evidence="tally", binding=failure)
    derivation = write("derivation.json", dict(
        format="mceg-derivation-v1", id="ineligible", revision="1",
        rule=dict(id="logic.ineligibility_from_failed_necessary_condition", revision="1", **pin("rule.json")),
        vocabulary=pin("vocabulary.json"), scope=dict(id="screen", revision="1", **scope),
        arguments=dict(x="trial", e="advance", c="minimum"),
        premises=dict(necessary=dict(kind="assumption", binding=necessary), failure=review),
        conclusion=dict(predicate="Ineligible", args=["trial", "advance"])))
    goal = dict(
        id="count", revision="1", scope=domain, completion="Check for a shortfall against eight.",
        disposition="answered", answer=CLAIM,
        selection=dict(contract="run.json", claim="shortfall@1", subject="run", context="fixed",
                       assessment="count_review", reason=CLAIM),
        derivations=[dict(id="ineligible", revision="1", allow_assumptions=[necessary["sha256"]], **derivation)])
    write("study.json", dict(format="mceg-study-v1", id="screening", question="Did the run fall short?",
                             answer=CLAIM, goals=[goal]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    prepare(parser.parse_args().destination)
