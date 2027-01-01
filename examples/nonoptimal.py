"""Prepare an MCEG 0.6 study with two feasible points and exact integer scores."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

DOMAIN = "The integers from one through three."
PROTOCOL = "Minimize the square of the integer using exact arithmetic."
ANSWER = "Three fails to minimize the score on this domain."


def prepare(root):
    from mceg.dependencies import review_digest
    from mceg.validator import load_contract
    from mceg_rules import copy_to

    points = range(1, 4)
    x, y = 3, 2
    if x not in points or y not in points or y**2 >= x**2:
        raise ValueError("Both points must be feasible with a strict improvement")
    minimum = min(i**2 for i in points)
    if minimum != 1 or minimum >= x**2:
        raise ValueError("Check the independent enumeration")

    root = Path(root)
    hashes = copy_to(root, rule="nonoptimal")
    shutil.copyfile(__file__, root / "nonoptimal.py")

    def pin(name):
        return dict(source=name, sha256=sha256((root / name).read_bytes()).hexdigest())

    def write(name, data):
        (root / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return pin(name)

    script = pin("nonoptimal.py")
    scope = write("scope.json", dict(
        format="mceg-inference-scope-v1", id="integers", revision="1",
        vocabulary_sha256=hashes["vocabulary.json"], domain=DOMAIN, equality="Integer equality.",
        protocol=PROTOCOL, inputs=[script], objects=dict(
            points=dict(sort="Domain", definition=DOMAIN), square=dict(sort="Score", definition=PROTOCOL),
            three=dict(sort="Candidate", definition="3"), two=dict(sort="Candidate", definition="2"))))

    impl = dict(repository="local:example", revision="1", entry_points=[script["source"]])
    record = dict(
        schema_version="0.6", model=dict(id="search", name="Integer search", description=DOMAIN, implementation=impl),
        subjects=[dict(id="search", implementation=impl, selected_files={script["source"]: script["sha256"]})],
        contexts=[dict(id="fixed", scope=PROTOCOL)],
        domains=[dict(kind="numerical_evaluation", status="documented", description=DOMAIN,
                      conditions=[PROTOCOL], evidence=["enumeration"])],
        assumptions=[dict(statement=DOMAIN, evidence=["enumeration"])],
        limitations=[dict(statement="The result concerns this finite domain.", evidence=["enumeration"])],
        claims=[], evidence=[], assessments=[])
    method = dict(id="integers", revision="1")
    bindings, selections = {}, {}
    for key, statement, atom in [
        ("candidate", "Three is feasible.", dict(predicate="Feasible", args=["three", "points"])),
        ("witness", "Two is feasible.", dict(predicate="Feasible", args=["two", "points"])),
        ("better", "Four is less than nine.", dict(predicate="ScoresLess", args=["square", "two", "three"])),
        ("enumeration", "The minimum score is one. " + ANSWER, None),
    ]:
        claim, review = key + "_claim", key + "_review"
        artifacts = [script]
        if atom:
            bindings[key] = write(key + ".json", dict(
                format="mceg-premise-v1", scope_sha256=scope["sha256"], atom=atom, reason=statement,
                assessment=review, claim=claim + "@1", subject="search", context="fixed", method=method, evidence=key))
            artifacts.append(bindings[key])
        record["claims"].append(dict(id=claim, revision="1", kind="numerical_verification",
                                     scope=DOMAIN, statement=statement))
        record["evidence"].append(dict(
            id=key, kind="numerical_test", result="passed", subject="search", context="fixed", scope=DOMAIN,
            summary=statement, sources=[a["source"] for a in artifacts], artifacts=artifacts,
            provenance=dict(role="primary", location=script["source"], inspection="inspected", note=statement)))
        record["assessments"].append(dict(
            id=review, kind="evidence_support", origin="reviewed", subject="search", context="fixed",
            claim=claim, claim_revision="1", evidence=[key], status="supported", reasons=[statement],
            method=dict(**method, description="Check membership, square integers and enumerate the domain.")))
        selections[key] = dict(contract="search.json", claim=claim + "@1", subject="search",
                               context="fixed", assessment=review, reason=statement)
    contract = write("search.json", record)
    model = load_contract(root / "search.json")
    premises = {k: dict(
        kind="review", contract="search.json", contract_sha256=contract["sha256"], assessment=k + "_review",
        assessment_sha256=review_digest(model, "assessment", k + "_review"), digest_profile="mceg-json-v1",
        evidence=k, binding=binding) for k, binding in bindings.items()}
    derivation = write("derivation.json", dict(
        format="mceg-derivation-v1", id="nonoptimal", revision="1",
        rule=dict(id="optimization.nonoptimal_from_better_feasible", revision="1", **pin("rule.json")),
        vocabulary=pin("vocabulary.json"), scope=dict(id="integers", revision="1", **scope),
        arguments=dict(d="points", f="square", x="three", y="two"), premises=premises,
        conclusion=dict(predicate="Nonoptimal", args=["three", "points", "square"])))
    goal = dict(id="minimum", revision="1", scope=DOMAIN, completion=PROTOCOL,
                disposition="answered", answer=ANSWER, selection=selections["enumeration"],
                progress=[selections[k] for k in bindings],
                derivations=[dict(id="nonoptimal", revision="1", **derivation)])
    write("study.json", dict(format="mceg-study-v1", id="integer_search", question="Does three minimize the score?",
                             answer=ANSWER, goals=[goal]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    prepare(parser.parse_args().destination)
