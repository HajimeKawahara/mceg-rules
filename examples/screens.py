"""Check two synthetic rows with individual rules or linked applications."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

DOMAIN = "The two candidates red and blue."
PROTOCOL = "Minimize the direct integer score. The inclusive cutoff for either test is two."
ANSWER = "Red passes the proxy and has the smallest direct score. Neither candidate passes the direct test."
SCORES = {"red": (1, 3), "blue": (4, 6)}

# Keep the claimed conclusions independent of the declarations being tested.
CASES = {
    "counterexample": (
        dict(d="both", x="red", p="proxy", q="direct"),
        dict(member="Feasible red both", holds="Satisfies red proxy", failure="Fails red direct"),
        "Nonimplication both proxy direct"),
    "unique-minimizer": (
        dict(d="both", f="score", x="red", u="four", l="five"),
        dict(member="Feasible red both", upper="ScoreAtMost red score four",
             gap="StrictlyBelow four five", others="LowerBoundOnOthers both red score five"),
        "UniqueMinimizer red both score"),
    "subset": (
        dict(a="restricted", b="both", f="score", t="two"),
        dict(inclusion="Subset restricted both", excluded="NoFeasibleAtOrBelow both score two"),
        "NoFeasibleAtOrBelow restricted score two"),
}
OBJECTS = {
    "both": ("Domain", DOMAIN), "restricted": ("Domain", "Only red."),
    "red": ("Candidate", "The red row."), "score": ("Score", "Second entry in each row."),
    "proxy": ("Condition", "First entry at most two."),
    "direct": ("Condition", "Second entry at most two."),
    "two": ("Level", "2"), "four": ("Level", "4"), "five": ("Level", "5"),
    "three": ("Level", "3"), "six": ("Level", "6"), "halfway": ("Level", "5/2"),
    "blue": ("Candidate", "The blue row."),
    "eligible": ("Eligibility", "Pass both tests."),
}

# Each entry gives a selector, arguments, leaf premises, prior steps and an authored target.
CHAINS = {
    "whole": (
        "lower-bound@2", dict(d="both", f="score", l="three", t="two"),
        dict(bound="LowerBoundOn both score three", gap="StrictlyAbove three two"), {},
        "NoFeasibleAtOrBelow both score two"),
    "restriction": (
        "subset@2", dict(a="restricted", b="both", f="score", t="two"),
        dict(inclusion="Subset restricted both"), dict(excluded="whole"),
        "NoFeasibleAtOrBelow restricted score two"),
    "order": (
        "separated-bounds@2", dict(a="three", u="four", l="five", b="six"),
        dict(upper="AtMost three four", gap="StrictlyBelow four five", lower="AtMost five six"), {},
        "StrictlyBelow three six"),
    "minimum": (
        "unique-minimizer@2", dict(d="both", f="score", x="red", u="three", l="six"),
        dict(member="Feasible red both", upper="ScoreAtMost red score three",
             others="LowerBoundOnOthers both red score six"), dict(gap="order"),
        "UniqueMinimizer red both score"),
    "nonoptimal": (
        "nonoptimal-values@3", dict(d="both", f="score", x="blue", y="red", a="three", b="six"),
        dict(candidate="Feasible blue both", witness="Feasible red both",
             left="HasScore score red three", right="HasScore score blue six"), dict(better="order"),
        "Nonoptimal blue both score"),
    "threshold": (
        "separated-bounds@2", dict(a="two", u="two", l="halfway", b="three"),
        dict(upper="AtMost two two", gap="StrictlyBelow two halfway", lower="AtMost halfway three"), {},
        "StrictlyBelow two three"),
    "failure": (
        "exceeded-limit", dict(x="red", f="score", a="three", t="two", c="direct"),
        dict(value="HasScore score red three", limit="RequiresScoreAtMost direct score two"),
        dict(above="threshold"), "Fails red direct"),
    "ineligible": (
        "failed-condition@2", dict(x="red", e="eligible", c="direct"),
        dict(necessary="Requires eligible direct"), dict(failure="failure"),
        "Ineligible red eligible"),
}


def atom(text):
    predicate, *args = text.split()
    return dict(predicate=predicate, args=args)


def prepare(root, *, chains=False):
    from mceg_rules import copy_to

    if not (set(SCORES) == {"red", "blue"} and SCORES["red"][0] <= 2
            and 2 < 5/2 <= SCORES["red"][1] == 3 and 3 <= 4 < 5 <= SCORES["blue"][1] == 6):
        raise ValueError("Recheck the finite example")
    root = Path(root)
    root.mkdir(parents=True)
    shutil.copyfile(__file__, root / "screens.py")

    def pin(name):
        return dict(source=name, sha256=sha256((root / name).read_bytes()).hexdigest())

    def write(name, data):
        (root / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return pin(name)

    # The enumeration is direct evidence. All formal leaves are explicit assumptions.
    script = pin("screens.py")
    impl = dict(repository="local:example", revision="1", entry_points=["screens.py"])
    write("table.json", dict(
        schema_version="0.6", model=dict(id="scores", name="Two rows", description=DOMAIN, implementation=impl),
        subjects=[dict(id="table", implementation=impl, selected_files={"screens.py": script["sha256"]})],
        contexts=[dict(id="fixed", scope=PROTOCOL)],
        domains=[dict(kind="numerical_evaluation", status="documented", description=DOMAIN,
                      conditions=[PROTOCOL], evidence=["rows"])],
        assumptions=[dict(statement=DOMAIN, evidence=["rows"])],
        limitations=[dict(statement="No unlisted candidates were tested.", evidence=["rows"])],
        claims=[dict(id="count", revision="1", kind="numerical_verification", scope=DOMAIN, statement=ANSWER)],
        evidence=[dict(id="rows", kind="numerical_test", result="passed", subject="table", context="fixed",
                       scope=DOMAIN, summary=ANSWER, sources=["screens.py"], artifacts=[script],
                       provenance=dict(role="primary", location="screens.py", inspection="inspected", note=ANSWER))],
        assessments=[dict(id="read", kind="evidence_support", origin="reviewed", subject="table", context="fixed",
                          claim="count", claim_revision="1", evidence=["rows"], status="supported", reasons=[ANSWER],
                          method=dict(id="compare", revision="1", description="Compare the four integers."))]))
    steps = CHAINS if chains else {k.replace("-", "_"): (k, args, facts, {}, target)
                                   for k, (args, facts, target) in CASES.items()}
    scopes, refs, leaves = {}, {}, {}
    for name, (key, args, facts, prior, conclusion) in steps.items():
        copy_to(root / name, rule=key)
        rule = json.loads((root / name / "rule.json").read_bytes())
        vocab = pin(name + "/vocabulary.json")
        if vocab["sha256"] not in scopes:
            sorts = json.loads((root / vocab["source"]).read_bytes())["sorts"]
            objects = {k: dict(sort=t, definition=d) for k, (t, d) in OBJECTS.items() if t in sorts}
            scope = write(name + "/scope.json", dict(
                format="mceg-inference-scope-v1", id=name, revision="1", vocabulary_sha256=vocab["sha256"],
                domain=DOMAIN, protocol=PROTOCOL, equality="Exact numbers and named rows.", inputs=[script],
                objects=objects))
            scopes[vocab["sha256"]] = dict(id=name, revision="1", **scope)
        scope = scopes[vocab["sha256"]]
        premises = {}
        leaves[name] = set()
        for label, fact in facts.items():
            binding = write(name + "/" + label + ".json", dict(
                format="mceg-assumption-v1", scope_sha256=scope["sha256"], atom=atom(fact),
                reason="Use the two explicit rows and integer comparisons in screens.py."))
            premises[label] = dict(kind="assumption", binding=binding)
            leaves[name].add(binding["sha256"])
        for label, parent in prior.items():
            premises[label] = dict(kind="prior", derivation=refs[parent])
            leaves[name].update(leaves[parent])
        ref = write(name + "/application.json", dict(
            format="mceg-derivation-v1", id=name, revision="1", arguments=args, premises=premises,
            rule=dict(id=rule["id"], revision=rule["revision"], **pin(name + "/rule.json")),
            vocabulary=vocab, scope=scope, conclusion=atom(conclusion)))
        refs[name] = dict(id=name, revision="1", **ref)
    selected = ("restriction", "minimum", "nonoptimal", "ineligible") if chains else steps
    roots = [dict(refs[k], allow_assumptions=sorted(leaves[k])) for k in selected]
    goal = dict(id="compare", revision="1", scope=DOMAIN, completion=PROTOCOL, disposition="answered",
                answer=ANSWER, derivations=roots, selection=dict(contract="table.json", claim="count@1",
                subject="table", context="fixed", assessment="read", reason=ANSWER))
    write("study.json", dict(format="mceg-study-v1", id="screens", question="Which checks pass?",
                             answer=ANSWER, goals=[goal]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--chains", action="store_true", help="Use shared scopes and pinned prior steps")
    args = parser.parse_args()
    prepare(args.destination, chains=args.chains)
