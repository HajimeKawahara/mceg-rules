"""Compute an exact example. Pass a new directory to prepare an MCEG 0.6 study."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import shutil

DOMAIN = "One shared real prediction x in [0, 5]."
SCORE = "F(x) = max(|x|, |x - 5|) for observations 0 and 5."
PROTOCOL = "Both absolute residuals must be at most 2 in the same units."
REASONS = {
    "bound": "For every x, the triangle inequality gives 5 <= |x| + |x - 5| <= 2 F(x).",
    "gap": "The exact lower bound 5/2 strictly exceeds the cutoff 2.",
    "joint": "The first observation requires x <= 2 and the second requires x >= 3.",
}


def check_numbers():
    """Check the bound, its attaining point and a separate interval test."""
    left, right, cutoff = 0, 5, 2
    lower = Fraction(right - left, 2)
    middle = Fraction(left + right, 2)
    worst = max(abs(middle - left), abs(middle - right))
    if worst != lower or lower != Fraction(5, 2) or lower <= cutoff:
        raise ValueError("Check the minimax bound and strict gap")
    if left + cutoff >= right - cutoff:
        raise ValueError("The acceptance intervals intersect")
    return lower


def prepare(root):
    from mceg.dependencies import review_digest
    from mceg.validator import load_contract
    from mceg_rules import copy_to

    check_numbers()
    root = Path(root)
    hashes = copy_to(root, rule="lower-bound")
    shutil.copyfile(__file__, root / "lower_bound.py")

    def pin(name):
        return dict(source=name, sha256=sha256((root / name).read_bytes()).hexdigest())

    def write(name, data):
        (root / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return pin(name)

    scope = write("scope.json", dict(
        format="mceg-inference-scope-v1", id="pair", revision="1",
        vocabulary_sha256=hashes["vocabulary.json"], domain=DOMAIN, equality="Real equality.",
        protocol=PROTOCOL, inputs=[pin("lower_bound.py")], objects=dict(
            interval=dict(sort="Domain", definition=DOMAIN), worst=dict(sort="Score", definition=SCORE),
            half_span=dict(sort="Level", definition="5/2"), cutoff=dict(sort="Level", definition="2"))))
    method = dict(id="intervals", revision="1")
    atoms = {
        "bound": dict(predicate="LowerBoundOn", args=["interval", "worst", "half_span"]),
        "gap": dict(predicate="StrictlyAbove", args=["half_span", "cutoff"]),
    }
    bindings = {k: write(k + ".json", dict(
        format="mceg-premise-v1", scope_sha256=scope["sha256"], atom=atom, reason=REASONS[k],
        assessment=k + "_review", claim=k + "_claim@1", subject="pair", context="fixed",
        method=method, evidence=k)) for k, atom in atoms.items()}

    # The direct result uses disjoint intervals. Each formal premise has its own review.
    impl = dict(repository="local:example", revision="1", entry_points=["lower_bound.py"])
    contract = dict(
        schema_version="0.6", model=dict(id="pair", name="Shared prediction", description=SCORE, implementation=impl),
        subjects=[dict(id="pair", implementation=impl, selected_files={"lower_bound.py": pin("lower_bound.py")["sha256"]})],
        contexts=[dict(id="fixed", scope=PROTOCOL)],
        domains=[dict(kind="numerical_evaluation", status="documented", description=DOMAIN,
                      conditions=[PROTOCOL], evidence=list(REASONS))],
        assumptions=[dict(statement=DOMAIN, evidence=["bound"])],
        limitations=[dict(statement="Separate predictions can fit both targets.", evidence=["joint"])],
        claims=[], evidence=[], assessments=[])
    selections = {}
    for k, reason in REASONS.items():
        sources = ["lower_bound.py"] + ([k + ".json"] if k in bindings else [])
        contract["claims"].append(dict(id=k + "_claim", revision="1", kind="numerical_verification",
                                       scope=DOMAIN, statement=reason))
        contract["evidence"].append(dict(
            id=k, kind="numerical_test", result="passed", subject="pair", context="fixed", scope=DOMAIN,
            summary=reason, sources=sources, artifacts=[pin(s) for s in sources],
            provenance=dict(role="primary", location="lower_bound.py", inspection="inspected", note=reason)))
        contract["assessments"].append(dict(
            id=k + "_review", kind="evidence_support", origin="reviewed", subject="pair", context="fixed",
            claim=k + "_claim", claim_revision="1", method=dict(
                **method, description="Apply the triangle inequality and check the midpoint and intervals exactly."),
            evidence=[k], status="supported", reasons=[reason]))
        selections[k] = dict(contract="pair.json", claim=k + "_claim@1", subject="pair",
                             context="fixed", assessment=k + "_review", reason=reason)
    record = write("pair.json", contract)
    model = load_contract(root / "pair.json")
    premises = {k: dict(
        kind="review", contract="pair.json", contract_sha256=record["sha256"], assessment=k + "_review",
        assessment_sha256=review_digest(model, "assessment", k + "_review"), digest_profile="mceg-json-v1",
        evidence=k, binding=binding) for k, binding in bindings.items()}
    derivation = write("derivation.json", dict(
        format="mceg-derivation-v1", id="no_joint_fit", revision="1",
        rule=dict(id="optimization.infeasible_from_lower_bound", revision="1", **pin("rule.json")),
        vocabulary=pin("vocabulary.json"), scope=dict(id="pair", revision="1", **scope),
        arguments=dict(d="interval", f="worst", l="half_span", t="cutoff"), premises=premises,
        conclusion=dict(predicate="NoFeasibleAtOrBelow", args=["interval", "worst", "cutoff"])))
    answer = "No shared prediction in [0, 5] meets both tolerances."
    goal = dict(
        id="fit", revision="1", scope=DOMAIN, completion=PROTOCOL,
        disposition="answered", answer=answer, selection=selections["joint"],
        progress=[selections["bound"], selections["gap"]],
        derivations=[dict(id="no_joint_fit", revision="1", **derivation)])
    write("study.json", dict(
        format="mceg-study-v1", id="two_observations", question="Can one prediction pass both tests?",
        answer=answer, goals=[goal]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", type=Path)
    args = parser.parse_args()
    print(f"Minimum worst residual {check_numbers()} > 2. No joint fit.")
    if args.destination:
        prepare(args.destination)
