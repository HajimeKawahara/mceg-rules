"""Replay one pinned rule in a trusted Lean project. Never run project code from a study."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
RULE = "bb6da707099d395154db8d2ad80e77e7cc4a8cb4db894dc11e4e481fddc578bc"
VOCAB = "3ab4883c10f7ce0b78aec70b3c9813e6be3256b6918dc8c10909ca6fa80ffef9"


class Translation(NamedTuple):
    prefix: str
    rule: str
    vocabulary: str
    binders: str
    theorem: str
    vocabulary_prefix: str | None = None

    def filename(self, name):
        if name == "vocabulary.json" and self.vocabulary_prefix is not None:
            return self.vocabulary_prefix + name
        return self.prefix + name


RULES = {
    "two-witnesses": Translation("", RULE, VOCAB, "{α : Type}", "MCEGRules.twoWitnesses"),
    "lower-bound": Translation(
        "lower_bound.",
        "e4d73a01314936c0f58d4f3222f6a4768da96406297253f70f60b04439dd6fed",
        "c6119c6fe318a485484a7a8d49d7eb97c745085eba1903e5348a477d8e292d4e",
        "{α β : Type} [Preorder β]", "MCEGRules.infeasibleFromLowerBound",
    ),
    "failed-condition": Translation(
        "failed_condition.",
        "6d2db1f97cfaee6936723495359c87cacd27fa1a7375485ed6d6d8908ec5253c",
        "366f471c36d864f2824706602ff66487f5e73f6b349d237565a52f3db8c3dfe1",
        "{α : Type}", "MCEGRules.ineligibleFromFailedCondition",
    ),
    "nonoptimal": Translation(
        "nonoptimal.",
        "619515d79e9fe8afe687ade03a799951649e5a229acb809adb8db0bd32779660",
        "7b6b4ccdebeaf7782c19b4c98a7d00c0a9fc9b8f4df318635a7adc255fa4e9ed",
        "{α β : Type} [Preorder β]", "MCEGRules.nonoptimalFromBetterFeasible",
    ),
    "separated-bounds": Translation(
        "separated_bounds.",
        "c2d71c1e97097ce58aecc769b2628f61091af73c5e42f2501a1c25c2f4ad0068",
        "211aa78fa8c9b83edc81a252aca125a9d3c2ca3da1404649ddac09eb58264dcd",
        "{β : Type} [Preorder β]", "MCEGRules.strictOrderFromSeparatedBounds",
    ),
    "nonoptimal-values": Translation(
        "nonoptimal_values.",
        "4bbd7fa1677db7595526a6fc40288a0ee023d935fb3876a530a9f09ccf8fba4c",
        "211aa78fa8c9b83edc81a252aca125a9d3c2ca3da1404649ddac09eb58264dcd",
        "{α β : Type} [Preorder β]", "MCEGRules.nonoptimalFromScoreValues",
        vocabulary_prefix="separated_bounds.",
    ),
    "counterexample": Translation(
        "counterexample.",
        "ba4dbb157fa3db9116858085075355a447b19c5bf808abc4ab684d372885b4f0",
        "50e193d014cc458ac070ae2533e501091b0db2e8a140c787b0ee1e8e09c1bc7c",
        "{α : Type}", "MCEGRules.nonimplicationFromCounterexample",
    ),
    "unique-minimizer": Translation(
        "unique_minimizer.",
        "9213c52e6379c3abad5a55d717b9fd8765e72bd8e9ea11ab4487b60296eb56f1",
        "83e33e0daf81b736ed55693d06c147c572f91c805648df27a052f75b89c9b50e",
        "{α β : Type} [Preorder β]", "MCEGRules.uniqueMinimizerFromSeparatedBounds",
    ),
    "subset": Translation(
        "subset.",
        "790c904c1ab203244ad6d4e44fc5312df1fea4c54b669e009163e2d7a1bc68e5",
        "d226606ecc25e9779ccf91ca6a5e1ee847a340878f2134b93f31bb9a03ed5a7b",
        "{α β : Type} [LE β]", "MCEGRules.infeasibilityOnSubset",
    ),
}
# Existing selectors keep their original declaration bytes. New revisions
# share a vocabulary and reuse the same theorem and parameter order.
FEASIBILITY = "77d3f88b8410a0f2fa6c73a57f5558cb37235f82232c926bfcf30da4d33981d6"
BOUNDED_SCORES = "38ca4e391cfd507daae8960f277a1b1ed97e5beb6e076a52d042c939ba6ebd62"
RULES.update({
    "lower-bound@2": RULES["lower-bound"]._replace(
        prefix="lower_bound_v2.", rule="70cf03f3d596c3518e8d686ea01520c501f4d9360a4fea390aabe18cf559f91d",
        vocabulary=FEASIBILITY, vocabulary_prefix="feasibility_v2.",
    ),
    "subset@2": RULES["subset"]._replace(
        prefix="subset_v2.", rule="f91313c83df29087f09a322f7f0a3218df17cf101673345916b447e6f07c15e1",
        vocabulary=FEASIBILITY, vocabulary_prefix="feasibility_v2.",
    ),
    "separated-bounds@2": RULES["separated-bounds"]._replace(
        prefix="separated_bounds_v2.", rule="3a9393968eed0cbfca0fffbc00781e209941a6c74be132dce5fffee5587660e7",
        vocabulary=BOUNDED_SCORES, vocabulary_prefix="bounded_scores_v2.",
    ),
    "nonoptimal-values@3": RULES["nonoptimal-values"]._replace(
        prefix="nonoptimal_values_v3.", rule="1c36fbce3d5cd80d24e6519bb6d926f5036b361ddbaba257bcc2db96bb8150e2",
        vocabulary=BOUNDED_SCORES, vocabulary_prefix="bounded_scores_v2.",
    ),
    "unique-minimizer@2": RULES["unique-minimizer"]._replace(
        prefix="unique_minimizer_v2.", rule="75eeb2d2d8f3cce7713adc1e71cb6404521c98fc0a24cff474d29a2655078571",
        vocabulary=BOUNDED_SCORES, vocabulary_prefix="bounded_scores_v2.",
    ),
    "failed-condition@2": RULES["failed-condition"]._replace(
        prefix="failed_condition_v2.", rule="e83f3760bec2344a18543a7545a3b7231f371940674edbd36fa230164f999249",
        vocabulary=BOUNDED_SCORES, vocabulary_prefix="bounded_scores_v2.",
    ),
    "exceeded-limit": Translation(
        "exceeded_limit.", "d40c1e6f88546398d26d8c4c8f885b326558b8441a341e8ea7dec9e205eb1f12",
        BOUNDED_SCORES, "{α β : Type} [Preorder β]", "MCEGRules.failureFromExceededUpperLimit",
        vocabulary_prefix="bounded_scores_v2.",
    ),
})

SORTS = {
    "Element": "α", "AdmissibleSet": "Set α",
    "Domain": "Set α", "Score": "α → β", "Level": "β",
    "Candidate": "α", "Eligibility": "α → Prop", "Condition": "α → Prop",
}
SYNTAX = {
    "Member": "{} ∈ {}", "Distinct": "{} ≠ {}", "Nontrivial": "Set.Nontrivial {}",
    "LowerBoundOn": "∀ x ∈ {0}, {2} ≤ {1} x",
    "StrictlyAbove": "{1} < {0}",
    "NoFeasibleAtOrBelow": "¬ ∃ x ∈ {0}, {1} x ≤ {2}",
    "RequiresScoreAtMost": "∀ y, {0} y → {1} y ≤ {2}",
    "Requires": "∀ y, {0} y → {1} y",
    "Satisfies": "{1} {0}",
    "Nonimplication": "¬ ∀ z ∈ {0}, {1} z → {2} z",
    "Subset": "{} ⊆ {}",
    "ScoreAtMost": "{1} {0} ≤ {2}",
    "LowerBoundOnOthers": "∀ z ∈ {0}, z ≠ {1} → {3} ≤ {2} z",
    "UniqueMinimizer": "{0} ∈ {1} ∧ ∀ z ∈ {1}, z ≠ {0} → {2} {0} < {2} z",
    "Fails": "¬ {1} {0}",
    "Ineligible": "¬ {1} {0}",
    "AtMost": "{} ≤ {}",
    "StrictlyBelow": "{} < {}",
    "HasScore": "{0} {1} = {2}",
    "Feasible": "{} ∈ {}",
    "ScoresLess": "{0} {1} < {0} {2}",
    "Nonoptimal": "{0} ∈ {1} ∧ ¬ ∀ z ∈ {1}, {2} {0} ≤ {2} z",
}


def select(key=None, application=None):
    if key is not None:
        if key not in RULES:
            raise ValueError(f"Unknown rule {key}")
        return RULES[key]
    digest = (application["rule"]["sha256"] if application is not None
              else sha256((ROOT / "rule.json").read_bytes()).hexdigest())
    for spec in RULES.values():
        if spec.rule == digest:
            return spec
    raise ValueError("Unrecognized rule digest")


def read(name, digest):
    raw = (ROOT / name).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Review translation after changing {name}")
    return json.loads(raw)


def _translate(spec, application):
    # A standalone copy contains one pair under the original, unprefixed names.
    local = (ROOT / spec.filename("rule.json")).is_file()
    rule = read(spec.filename("rule.json") if local else "rule.json", spec.rule)
    vocabulary = read(spec.filename("vocabulary.json") if local else "vocabulary.json", spec.vocabulary)
    if rule["vocabulary_sha256"] != spec.vocabulary or rule["proof_reference"] != spec.theorem:
        raise ValueError("Vocabulary or theorem mismatch")
    # Parameter and hypothesis order come from the byte-pinned declaration.
    types = rule["variables"]
    names = rule["premises"]

    def statement(name, premises, conclusion, args):
        if premises.keys() != names.keys() or args.keys() != types.keys():
            raise ValueError("Expected the declared premises and arguments")
        # A non-strict bound may use the value itself. Only pinned names reach Lean.
        variables = {}
        for k in types:
            first = variables.setdefault(args[k], k)
            if types[first] != types[k]:
                raise ValueError("A reference cannot have different sorts")
        for guard in rule.get("guards", []):
            x, y = guard["different_refs"]
            if args[x] == args[y]:
                raise ValueError("Expected distinct argument references")

        def atom(row):
            predicate = row["predicate"]
            if predicate not in vocabulary["predicates"] or any(k not in variables for k in row["args"]):
                raise ValueError("Unknown predicate or argument")
            terms = [variables[k] for k in row["args"]]
            if [types[t] for t in terms] != vocabulary["predicates"][predicate]["sorts"]:
                raise ValueError("Ill-typed predicate")
            return SYNTAX[predicate].format(*terms)

        params = " ".join(f"({k} : {SORTS[types[k]]})" for k in variables.values())
        terms = [variables[args[k]] for k in types]
        hyps = " ".join(f"({k} : {atom(premises[k])})" for k in names)
        return (f"theorem {name} {spec.binders} {params} {hyps} : {atom(conclusion)} :=\n"
                f"  {spec.theorem} {' '.join(terms)} {' '.join(names)}\n")

    result = "import MCEGRules\n"
    result += statement("ruleCheck", names, rule["conclusion"], {k: k for k in types})
    if application is not None:
        if (application["status"] != "conditional" or application["rule"]["sha256"] != spec.rule
                or application["vocabulary"]["sha256"] != spec.vocabulary):
            raise ValueError("Expected a resolved application of this exact rule")
        if any("actual" not in v for v in application["premises"].values()):
            raise ValueError("A premise is missing its supplied atom")
        inputs = {k: v["actual"] for k, v in application["premises"].items()}
        result += statement("applicationCheck", inputs, application["conclusion"], application["arguments"])
    return result


def translate(application=None, *, rule=None):
    return _translate(select(rule, application), application)


def replay(application=None, *, rule=None):
    spec = select(rule, application)
    program = _translate(spec, application)
    targets = [spec.theorem, "ruleCheck"]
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
    parser.add_argument("--rule", choices=RULES, help="Defaults to the application or local rule.json")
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
    replay(data, rule=opts.rule)
