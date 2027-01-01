# MCEG Rules

Copy a small, pinned inference rule into a study and optionally replay its
application in Lean. Each rule draws a conditional conclusion from premises
that the study supplies.

| Selection | Rule | Conclusion |
| --- | --- | --- |
| `two-witnesses` (default) | [`logic.nonuniqueness_from_two_witnesses`](mceg_rules/rule.json) | One admissible set contains two different elements. |
| `lower-bound` | [`optimization.infeasible_from_lower_bound`](mceg_rules/lower_bound.rule.json) | No candidate in the specified domain meets the score cutoff. |
| `failed-condition` | [`logic.ineligibility_from_failed_necessary_condition`](mceg_rules/failed_condition.rule.json) | One candidate fails a necessary condition for the specified purpose. |
| `nonoptimal` | [`optimization.nonoptimal_from_better_feasible`](mceg_rules/nonoptimal.rule.json) | A feasible candidate fails to minimize the score globally. |
| `separated-bounds` | [`order.strict_order_from_separated_bounds`](mceg_rules/separated_bounds.rule.json) | Separated bounds establish a strict comparison. |
| `nonoptimal-values` | [`optimization.nonoptimal_from_better_feasible` revision 2](mceg_rules/nonoptimal_values.rule.json) | The comparison of two score values rules out a global minimizer. |
| `counterexample` | [`logic.nonimplication_from_counterexample`](mceg_rules/counterexample.rule.json) | A member satisfies one condition and fails another, refuting a universal implication. |
| `unique-minimizer` | [`optimization.unique_minimizer_from_separated_bounds`](mceg_rules/unique_minimizer.rule.json) | One member strictly beats every other member on a single objective. |
| `subset` | [`logic.infeasibility_on_subset`](mceg_rules/subset.rule.json) | An exclusion on a larger set holds on its subset under the same score and cutoff. |
| `exceeded-limit` | [`logic.failure_from_exceeded_upper_limit`](mceg_rules/exceeded_limit.rule.json) | A score strictly above a necessary upper limit rules out the condition. |

## Use the declarations offline

```sh
python -m pip install mceg-rules==0.0.3
python -m mceg_rules mceg/inference/two-witnesses
python -m mceg_rules --rule lower-bound mceg/inference/lower-bound
python -m mceg_rules --rule failed-condition mceg/inference/failed-condition
python -m mceg_rules --rule nonoptimal mceg/inference/nonoptimal
python -m mceg_rules --rule separated-bounds mceg/inference/separated-bounds
python -m mceg_rules --rule nonoptimal-values mceg/inference/nonoptimal-values
```

Each command creates a new directory containing `rule.json` and
`vocabulary.json` and prints their SHA-256 digests. The equivalent Python
call is `copy_to(directory, rule="lower-bound")` from `mceg_rules`. Use
`--proof` or `proof=True` to include the locked Lean project and evaluator.
All earlier selectors retain their original declaration and vocabulary bytes.

Pin the rule ID, revision, both digests and the study's domain, data selection,
score definition, units and tolerance. [MCEG](https://github.com/HajimeKawahara/mceg)
0.6 or later reads applications. The packages install independently.
Copying the files requires only the Python standard library.

## How can one inference supply the next?

Version 0.0.3 adds explicit selectors for rules that work together. Use
the selector exactly as shown, for example
`python -m mceg_rules --rule lower-bound@2 work/bound`. The number selects
the rule revision. Each row below uses one shared vocabulary.

| Vocabulary | Producer | Conclusion used as a premise | Consumer |
| --- | --- | --- | --- |
| [Feasibility](mceg_rules/feasibility_v2.vocabulary.json) | `lower-bound@2` | `NoFeasibleAtOrBelow(d, f, t)` | `subset@2` |
| [Bounded scores](mceg_rules/bounded_scores_v2.vocabulary.json) | `separated-bounds@2` | `StrictlyBelow(a, b)` | `unique-minimizer@2` or `nonoptimal-values@3` |
| Bounded scores | `separated-bounds@2` | `StrictlyBelow(t, a)` | `exceeded-limit` |
| Bounded scores | `exceeded-limit` | `Fails(x, c)` | `failed-condition@2` |

In a chain, pin **one scope** covering all objects, data, units and the
protocol. Pass the earlier application as a `prior`. MCEG rechecks its
dependencies and requires the same scope digest and the exact instantiated
atom. Describe a subset and its parent as two objects in that scope.
For example, restrict a vector of weights by fixing some entries to zero
while keeping the same score and cutoff. A different score needs a new
argument for the exclusion.

Keep frozen work on its pinned revisions. To use a new vocabulary, create
a fresh scope and reassess the premise bindings under it. An identical
predicate name alone cannot establish compatibility.

### A strict comparison needs an interpretation

Suppose the measured score of x equals a. The rule `exceeded-limit` needs
a strict comparison and a project-supplied requirement.

$$
f(x)=a,\quad t<a,\quad \forall y,\ C(y)\Rightarrow f(y)\le t
\quad\Longrightarrow\quad \neg C(x).
$$

Supply the last premise as `RequiresScoreAtMost(c, f, t)`. A tie leaves
failure unproved. With interval data, use a symbolic name for the actual
score and prove it exceeds the cutoff using its lower bound. An upper
bound alone cannot establish failure. The subsequent rule also needs
`Requires(e, c)` to conclude ineligibility for purpose e.

### Run the linked example

From this checkout with MCEG 0.6 installed, run the following. The
example keeps the direct enumeration separate from the explicit leaf
assumptions. Four selected conclusions depend on eight applications.

```sh
out=$(mktemp -d)
python -m examples.screens --chains "$out/linked"
mceg state "$out/linked/study.json" --freeze "$out/record.json"
mceg state "$out/linked/study.json" --verify "$out/record.json" --export "$out/candidate"
(cd "$out/candidate" && mceg state study.json --verify release.json --json) > "$out/verified.json"
# After the optional Lean build below
for id in whole restriction order minimum nonoptimal threshold failure ineligible; do
  python mceg_rules/check.py --state "$out/verified.json" --id "$id@1"
done
```

The order 3 < 6 supports two results. Red is the unique minimum and
blue is nonoptimal. Red still fails the direct cutoff of 2. Membership
in the comparison set and eligibility for use are separate predicates.
The [Lean composition tests](tests/Chains.lean) check three fixed proofs
from their leaf hypotheses. Replay checks the individual applications.
The project remains responsible for the measurements, the set inclusion,
coverage of competitors and the choice of necessary conditions.

## Can the best candidate still fail?

[Two synthetic rows](examples/screens.py) separate three questions. Red
scores 1 on a proxy and 3 on the direct test. Blue scores 4 and 6. Both
tests require a score of at most 2.

* **Counterexample.** Red passes the proxy and fails the direct test.
  The proxy cannot guarantee success throughout this domain. An untested
  red row would leave the implication open.
* **Unique minimum.** Red scores at most 4. Every other direct score is
  at least 5. The strict gap proves that red alone minimizes this score.
  Account for every competitor in the declared set. Bounds for a sample
  cannot establish a minimum on an unexplored continuum.
* **Restriction.** Both direct scores exceed 2. Restricting the set to
  red preserves this exclusion. The direction matters. Changing the
  protocol, score or threshold requires a fresh argument.

Run from the checkout with MCEG 0.6 installed. Each exercise has a separate
scope and explicit assumptions. The script checks the integer table and
records the direct enumeration separately. Lean checks the implications
under the stated premises. The author is responsible for membership, the
two tests, the bounds and the full extent of the domain.

```sh
out=$(mktemp -d)
python -m examples.screens "$out/screens"
mceg state "$out/screens/study.json" --freeze "$out/record.json"
mceg state "$out/screens/study.json" --verify "$out/record.json" --json > "$out/screens.json"
# After the optional Lean build below
for id in counterexample unique_minimizer subset; do
  python mceg_rules/check.py --state "$out/screens.json" --id "$id@1"
done
```

## When do bounds determine the order of two values?

For values in one preorder, an upper bound on a and a lower bound on b
suffice when the bounds are strictly separated.

$$
a \le U < L \le b \implies a < b.
$$

The premises are `AtMost(a, U)`, `StrictlyBelow(U, L)` and `AtMost(L, b)`.
Either outer bound can be exact. Touching or overlapping bounds leave the
comparison open. The conclusion `StrictlyBelow(a, b)` concerns this pair.

For emulator scores, use an upper bound on the first reference score
and a lower bound on the second, in the same units. Justify each error
bound at the point where it is used. A maximum error on a validation
sample alone gives no guarantee at a new point.

The [integer example](examples/nonoptimal.py) derives 4 < 9 from
4 ≤ 5 < 8 ≤ 9. The `nonoptimal-values` rule consumes that conclusion as
a prior derivation in the same scope and vocabulary. `HasScore(f, y, a)`
and `HasScore(f, x, b)` identify the values with f(y) and f(x).
The original `nonoptimal` rule remains available for a direct comparison.

From the repository root with MCEG 0.6 and the Lean project below, run

```sh
out=$(mktemp -d)
python -m examples.nonoptimal --bounds "$out/search"
mceg state "$out/search/study.json" --freeze "$out/record.json"
mceg state "$out/search/study.json" --verify "$out/record.json" --export "$out/candidate"
(cd "$out/candidate" && mceg state study.json --verify release.json --json) > "$out/state.json"
python mceg_rules/check.py --state "$out/state.json" --id order@1
python mceg_rules/check.py --state "$out/state.json" --id nonoptimal@1
```

## Can a better feasible point rule out a global minimum?

Minimize the square of an integer over {1, 2, 3}. At 3 the score is 9.
The feasible point 2 scores 4, so 3 cannot be a global minimizer.
The witness itself can be improved. Here 1 scores 1.

| Structured statement | Meaning |
| --- | --- |
| `Feasible(x, d)`, `Feasible(y, d)` | Both candidates belong to the same domain. |
| `ScoresLess(f, y, x)` | The same objective gives f(y) < f(x). |
| `Nonoptimal(x, d, f)` | x belongs to d and fails to minimize f globally on d. |

Pin the domain, objective, data selection, penalties and units. A point
from a restricted search can serve as the witness after checking its
feasibility and score in the target problem. Ties and unresolved numerical
differences leave the strict premise open. The conclusion leaves local
optimality and the location of a global minimum open.

The [integer example](examples/nonoptimal.py) records three separate
premise reviews and checks the result independently by enumeration. With
MCEG 0.6 and the Lean project below, run

```sh
out=$(mktemp -d)
python -m examples.nonoptimal "$out/search"
mceg state "$out/search/study.json" --freeze "$out/record.json"
mceg state "$out/search/study.json" --verify "$out/record.json" --export "$out/candidate"
(cd "$out/candidate" && mceg state study.json --verify release.json --json) > "$out/state.json"
python mceg_rules/check.py --state "$out/state.json" --id nonoptimal@1
```

## Does this candidate qualify?

A protocol requires at least eight successes in ten fixed checks before
a run can advance. A candidate with seven successes fails that condition.
The conclusion applies only to this candidate under this protocol.

| Structured statement | Meaning |
| --- | --- |
| `Requires(e, c)` | Every candidate eligible under e satisfies c. |
| `Fails(x, c)` | Candidate x fails c. |
| `Ineligible(x, e)` | Candidate x is ineligible under e. |

Pin the domain, protocol revision, candidate and exact condition, including
how any uncertainty enters the comparison. An unknown result leaves
`failure` open. Eight successes satisfy the count requirement but other
conditions may still apply. The rule neither grants access to data nor
predicts what an unopened observation would show.

The [synthetic study](examples/failed_condition.py) carries the protocol
as an explicit assumption and binds the observed shortfall to its own
review. The count concerns the ten fixed checks only. To verify and replay
the example, install MCEG 0.6 and prepare the Lean project as described below.

```sh
out=$(mktemp -d)
python -m examples.failed_condition "$out/screen"
mceg state "$out/screen/study.json" --freeze "$out/record.json"
mceg state "$out/screen/study.json" --verify "$out/record.json" --export "$out/candidate"
(cd "$out/candidate" && mceg state study.json --verify release.json --json) > "$out/state.json"
python mceg_rules/check.py --state "$out/state.json" --id ineligible@1
```

## Can two observations be fitted together?

Suppose a single prediction x in [0, 5] must agree with measurements 0 and 5
to within 2. Each observation can be fitted separately. For the joint test,
define the score as the larger of the two absolute residuals.

$$
5 \le |x| + |x-5| \le 2 F(x), \qquad F(x) = \max(|x|, |x-5|).
$$

The triangle inequality gives a lower bound of 5/2 **everywhere** in the
domain. Since 5/2 exceeds 2, no x passes both tests. At a cutoff of 5/2
the midpoint passes. This is why the second premise is strict.

| Structured statement | Meaning |
| --- | --- |
| `LowerBoundOn(d, f, l)` | Every x in d satisfies l ≤ f(x). |
| `StrictlyAbove(l, t)` | t < l in the score's units. |
| `NoFeasibleAtOrBelow(d, f, t)` | There is no x in d with f(x) ≤ t. |

A failed search or the best sampled score cannot supply the first premise.
For a surrogate, a bound applies to that surrogate. Extending it to the
underlying model requires a separate argument, such as a uniform error bound
small enough to preserve the strict gap. A change in data selection or
weighting requires checking the bound for the new score.

### Run the synthetic study

[The example](examples/lower_bound.py) checks the exact fractions, records
the two premise reviews separately and supplies an independent direct result.
The first observation requires x ≤ 2 and the second requires x ≥ 3. The
example records are illustrative. In a real study, assess each premise
against its own evidence before adopting it.

```sh
python -m pip install mceg==0.6.0
out=$(mktemp -d)
python -m examples.lower_bound "$out/pair"
mceg state "$out/pair/study.json" --freeze "$out/record.json"
mceg state "$out/pair/study.json" --verify "$out/record.json" --export "$out/candidate"
(cd "$out/candidate" && mceg state study.json --verify release.json --json) > "$out/state.json"
```

The derivation `no_joint_fit@1` should be `conditional`. The MCEG check
verifies the bindings and substitutions. It reports `not_replayed` for the
separate Lean step. Run `python examples/lower_bound.py` without arguments
to check just the arithmetic using the standard library.

## Can two profiles pass the same test?

[The two-witness application excerpt](examples/application.json) concerns
functions on [0,1] with pointwise equality. The admitted functions have
integrals within 0.02 of 0.34. The quadratic x² has integral 1/3 and residual
1/150. The constant 17/50 has zero residual. They differ at zero. These three
observations supply the hypotheses. Distinct source paths alone cannot justify
the inequality. The conclusion concerns the allowed set and leaves the
underlying shape open.

## Optional proof check

From the repository root with elan installed, prepare the pinned toolchain
and dependencies once. Use only trusted sources for the project and evaluator.

```sh
(cd mceg_rules && lake exe cache get Mathlib.Data.Set.Subsingleton && lake build)
python mceg_rules/check.py
python mceg_rules/check.py --rule lower-bound
python mceg_rules/check.py --rule failed-condition
python mceg_rules/check.py --rule nonoptimal
python mceg_rules/check.py --rule separated-bounds
python mceg_rules/check.py --rule nonoptimal-values
CHECK_LEAN=1 python -m unittest discover -s tests
```

To replay the verified example above in the same shell, run

```sh
python mceg_rules/check.py --state "$out/state.json" --id no_joint_fit@1
```

In a copied proof project, run `python check.py` after building it. The
checker selects the local rule by digest. With `--state` and `--id`, it
selects the pinned application. Generate the state yourself from a verified
export. The evaluator does not authenticate the supplied JSON.

The two-witness translation maps elements to a Lean type and admissible sets
to sets over it. Membership and inequality imply
[Set.Nontrivial](https://leanprover-community.github.io/mathlib4_docs/Mathlib/Data/Set/Subsingleton.html).
The lower-bound translation maps the domain to a set and the score to a
function into a preordered type. The bound and cutoff share that type.
The failed-condition translation maps eligibility and its necessary condition
to predicates on a shared candidate type. Lean applies modus tollens at x.

Lean checks the translated rule and then the type formed from the supplied
premises and authored conclusion. Only fixed syntax and identifiers from
trusted declarations reach Lean. CI checks axiom reports and rejects
altered premises and conclusions. Numeric comparisons, the global bound,
the translation, empirical assumptions and Python implementation remain
separate obligations. Replay checks one application at a time.

## Publishing

Run the tests and build, then tag the tested main commit with a v-prefixed
version matching pyproject.toml. The release job publishes the checked
distributions on GitHub and uses PyPI trusted publishing with environment
`pypi` and workflow `release.yml`.
