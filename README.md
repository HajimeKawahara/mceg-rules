# MCEG Rules

Carry a small, pinned rule into a study. The first rule checks the logic behind a limited
claim about non-uniqueness. Two different elements of the same admissible set establish
that the set has at least two elements. The true profile can remain unknown.

## Use the declarations offline

```sh
python -m pip install mceg-rules==0.0.1
python -m mceg_rules mceg/inference/two-witnesses
```

The command creates a new directory and prints the SHA-256 of each file. Keep both
files with the study. Use the rule ID and revision, the printed hashes and your own
fixed domain, candidate class, data selection and tolerance. [MCEG](https://github.com/HajimeKawahara/mceg)
0.6 or later reads applications. The packages install independently. The rule has
no Python dependencies. Use `--proof` when copying to include the locked Lean
project and optional evaluator.

## Reading the synthetic example

[The application excerpt](examples/application.json) contains the fields consumed
by the proof check. The domain consists of functions on [0,1] with pointwise
equality. The admitted functions have integrals within 0.02 of 0.34. The quadratic
x² has integral 1/3 and residual 1/150. The constant 17/50 has zero residual.
They differ at zero. These three observations supply the hypotheses. Distinct
source paths alone cannot justify the inequality. The conclusion concerns the
allowed set and leaves the underlying shape open.

## Optional proof check

From the repository root with elan installed, prepare the pinned toolchain and
dependencies once. Use only trusted sources for the Lean project and evaluator.

```sh
cd mceg_rules
lake exe cache get Mathlib.Data.Set.Subsingleton
lake build
python check.py
cd ..
CHECK_LEAN=1 python -m unittest discover -s tests
```

In a fresh trusted checkout or a reviewed copy, also check the application in an
independently verified study. Generate the state yourself from the exported
candidate. Pass the resulting JSON and the chosen ID to the built project's
`check.py`, for example `python check.py --state /path/to/state.json --id profile_nonuniqueness@1`.
The checker never loads Lean code or Python modules from the state file.
The replay requires the specified toolchain and built dependencies. File and
substitution checks in MCEG remain available without Lean.

The translation fixes Element to a Lean type, AdmissibleSet to a set over that
type, Member to membership, Distinct to inequality and Nontrivial to
[Set.Nontrivial](https://leanprover-community.github.io/mathlib4_docs/Mathlib/Data/Set/Subsingleton.html).
The test checks the declaration bytes, translates the actual rule and uses
the compiled theorem to inhabit the translated type. For an application the
three supplied atoms and the authored conclusion independently determine a
second type. Only a fixed syntax and fresh identifiers reach Lean. CI checks
the transitive axiom reports and rejects a changed premise and a changed target.

Both proofs are conditional. The translation, scientific meaning of the
objects, integral values, observations and Python implementation remain
separate trust assumptions. The package does not authenticate state JSON.
Its evaluator checks one application at a time and makes no claim about
other rules in a chain.

## Publishing

Run the tests and build, then tag the tested main commit with a v-prefixed
version matching pyproject.toml. The release job publishes the checked
distributions on GitHub and uses PyPI trusted publishing with environment
`pypi` and workflow `release.yml`.
