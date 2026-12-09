# Linear Programming & Two-Phase Simplex Solver

Educational NumPy implementation of the primal simplex tableau method, with a Django web demonstration. SciPy HiGHS is used only in tests, not in the solver.

## Scope

Optimize a linear objective (max or min) subject to linear <=, >= or = constraints, signed right-hand sides and nonnegative decision variables. Phase I introduces artificial variables and tests feasibility; Phase II optimizes the original objective after removing artificial columns. Bland's pivot rule addresses cycling in exact arithmetic. Numerical tolerances, a pivot limit and final feasibility/objective checks avoid reporting an optimum on detected numerical failure.

The UI supports up to 30 variables and 30 constraints, finite coefficient magnitudes up to 1e8 and displays at most 60 pivot snapshots. Infeasible, unbounded and inconclusive problems have distinct status pages.

## Run locally

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000. Load the original example (maximum 10) or the mixed-constraint example (minimum 4). Local demo only; do not expose Django's development server publicly. Set a private DJANGO_SECRET_KEY for any non-demo deployment.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python manage.py check
python manage.py test simplex
```

The test suite retains 60 seeded bounded feasible max/min comparisons, adds 120 mixed-constraint comparisons with HiGHS, and covers redundant equalities, signed RHS, infeasibility, unboundedness, Beale's cycling example, iteration limits and HTTP status pages. The Chromium workflow exercises the two examples and an infeasible input and saves real screenshots. Consult the current [CI runs](https://github.com/aminegumi/linear-programming-solver/actions) for observed outcomes.

## Implementation and limits

- [Two-phase algorithm](simplex/simplex_algorithm.py)
- [Mathematical notes](docs/algorithm.md)
- [Regression and reference tests](simplex/tests.py)

This is a dense educational tableau solver, not a replacement for a production optimization library. It does not support free variables, integer programming, sparse large-scale optimization, rigorous infeasibility certificates or comprehensive numerical scaling. Floating-point tolerances can affect classification of ill-conditioned problems; the validation covers the tested domains only.
