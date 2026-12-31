"""Replay this one rule in a trusted Lean project. Never run project code from a study."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
RULE = "bb6da707099d395154db8d2ad80e77e7cc4a8cb4db894dc11e4e481fddc578bc"
VOCAB = "3ab4883c10f7ce0b78aec70b3c9813e6be3256b6918dc8c10909ca6fa80ffef9"
NAMES = ("left", "right", "distinct")
PARAMETERS = ("a", "b", "s")
SORTS = {"Element": "α", "AdmissibleSet": "Set α"}
SYNTAX = {"Member": "{} ∈ {}", "Distinct": "{} ≠ {}", "Nontrivial": "Set.Nontrivial {}"}


def read(name, digest):
    raw = (ROOT / name).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Review translation after changing {name}")
    return json.loads(raw)


def translate(application=None):
    rule = read("rule.json", RULE)
    vocabulary = read("vocabulary.json", VOCAB)
    if rule["vocabulary_sha256"] != VOCAB:
        raise ValueError("Vocabulary mismatch")

    def statement(name, premises, conclusion, args):
        if set(premises) != set(NAMES) or set(args) != set(PARAMETERS) or len(set(args.values())) != 3:
            raise ValueError("Expected three parameters, two different witnesses and three premises")
        # User strings only index the map. Generated code uses a closed alphabet.
        variables = {args[k]: k for k in PARAMETERS}
        types = rule["variables"]

        def atom(row):
            predicate = row["predicate"]
            terms = [variables[k] for k in row["args"]]
            if [types[t] for t in terms] != vocabulary["predicates"][predicate]["sorts"]:
                raise ValueError("Ill-typed predicate")
            return SYNTAX[predicate].format(*terms)

        params = " ".join(f"({k} : {SORTS[types[k]]})" for k in PARAMETERS)
        hyps = " ".join(f"({k} : {atom(premises[k])})" for k in NAMES)
        return (f"theorem {name} {{α : Type}} {params} {hyps} : {atom(conclusion)} :=\n"
                "  MCEGRules.twoWitnesses a b s left right distinct\n")

    result = "import MCEGRules\n"
    result += statement("ruleCheck", rule["premises"], rule["conclusion"], {k: k for k in PARAMETERS})
    if application is not None:
        if (application["status"] != "conditional" or application["rule"]["sha256"] != RULE
                or application["vocabulary"]["sha256"] != VOCAB):
            raise ValueError("Expected a resolved application of this exact rule")
        inputs = {k: v["actual"] for k, v in application["premises"].items()}
        result += statement("applicationCheck", inputs, application["conclusion"], application["arguments"])
    return result


def replay(application=None):
    program = translate(application)
    targets = ["MCEGRules.twoWitnesses", "ruleCheck"]
    if application is not None:
        targets.append("applicationCheck")
    program += "".join(f"#print axioms {name}\n" for name in targets)
    print(program, flush=True)
    result = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=ROOT, input=program,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(result.stdout, end="")
    result.check_returncode()
    for name in targets:
        if f"'{name}' does not depend on any axioms" not in result.stdout.splitlines():
            raise ValueError(f"Unexpected axiom dependencies for {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, help="Verified MCEG state JSON")
    parser.add_argument("--id", help="Derivation ID with @revision")
    opts = parser.parse_args()
    if bool(opts.state) != bool(opts.id):
        parser.error("Use --state with --id")
    data = None
    if opts.state:
        state = json.loads(opts.state.read_bytes())
        if state["invalid"] or state["release"]["status"] != "PASS" or "verified" not in state["release"]:
            parser.error("Supply the output of a successful state --verify --json")
        data = state["derivations"][opts.id]
    replay(data)
