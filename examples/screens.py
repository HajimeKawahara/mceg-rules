"""One synthetic comparison, three independent conditional conclusions."""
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
}


def atom(text):
    predicate, *args = text.split()
    return dict(predicate=predicate, args=args)


def prepare(root):
    from mceg_rules import copy_to

    if not (set(SCORES) == {"red", "blue"} and SCORES["red"][0] <= 2
            and 2 < SCORES["red"][1] <= 4 < 5 <= SCORES["blue"][1]):
        raise ValueError("Recheck the finite example")
    root = Path(root)
    root.mkdir(parents=True)
    shutil.copyfile(__file__, root / "screens.py")

    def pin(name):
        return dict(source=name, sha256=sha256((root / name).read_bytes()).hexdigest())

    def write(name, data):
        (root / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return pin(name)

    # One direct enumeration. The three formal exercises list their premises as assumptions.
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
    roots = []
    for key, (args, facts, conclusion) in CASES.items():
        copy_to(root / key, rule=key)
        name = key.replace("-", "_")
        rule = json.loads((root / key / "rule.json").read_bytes())
        vocab = pin(key + "/vocabulary.json")
        scope = write(key + "/scope.json", dict(
            format="mceg-inference-scope-v1", id=name, revision="1", vocabulary_sha256=vocab["sha256"],
            domain=DOMAIN, protocol=PROTOCOL, equality="Exact integers and named rows.", inputs=[script],
            objects={k: dict(sort=OBJECTS[k][0], definition=OBJECTS[k][1]) for k in args.values()}))
        premises = {}
        for label, fact in facts.items():
            binding = write(key + "/" + label + ".json", dict(
                format="mceg-assumption-v1", scope_sha256=scope["sha256"], atom=atom(fact),
                reason="Use the two explicit rows and integer comparisons in screens.py."))
            premises[label] = dict(kind="assumption", binding=binding)
        ref = write(key + "/application.json", dict(
            format="mceg-derivation-v1", id=name, revision="1", arguments=args, premises=premises,
            rule=dict(id=rule["id"], revision=rule["revision"], **pin(key + "/rule.json")),
            vocabulary=vocab, scope=dict(id=name, revision="1", **scope), conclusion=atom(conclusion)))
        roots.append(dict(id=name, revision="1", **ref,
                          allow_assumptions=[v["binding"]["sha256"] for v in premises.values()]))
    goal = dict(id="compare", revision="1", scope=DOMAIN, completion=PROTOCOL, disposition="answered",
                answer=ANSWER, derivations=roots, selection=dict(contract="table.json", claim="count@1",
                subject="table", context="fixed", assessment="read", reason=ANSWER))
    write("study.json", dict(format="mceg-study-v1", id="screens", question="Which checks pass?",
                             answer=ANSWER, goals=[goal]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    prepare(parser.parse_args().destination)
