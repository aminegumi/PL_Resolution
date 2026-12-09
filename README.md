# Linear Programming & Simplex Solver

Educational web application for exploring linear programming and the simplex tableau method with NumPy and Django.

## Mathematical scope
The initial tableau uses slack variables for constraints of the form Ax ≤ b with x ≥ 0 and a nonnegative right-hand side. The interface offers maximization and minimization; minimization behavior requires verification. A general Phase I feasibility algorithm is not implemented.

## Implementation
- [Algorithm](simplex/simplex_algorithm.py): initialization, pivot selection, minimum ratio test and tableau updates.
- [Django view](simplex/views.py): form handling and result formatting.
- templates/: input and results pages.

## Interactive demonstration

The browser workflow verifies the sample problem (objective 10) using Chromium. Genuine input and results screenshots are downloadable as the `simplex-demo-screenshots` artifact from [the successful workflow](https://github.com/aminegumi/linear-programming-solver/actions/runs/48318970133) (30-day retention).

## Local setup
```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
Use a Python 3.12 virtual environment. The automated workflow verifies installation and Django checks; interactive use has not been independently verified.

## Reference test case
Maximize 3x₁ + 2x₂ subject to x₁ + x₂ ≤ 4, x₁ ≤ 2, x₂ ≤ 3 and nonnegative variables. The mathematical optimum is x₁ = 2, x₂ = 2, objective = 10. The solver's expected decision variables are covered by an automated regression test. The browser interface has not been independently exercised.

## Automated tests

[Python tests](https://github.com/aminegumi/linear-programming-solver/actions/workflows/tests.yml) runs Django checks, the original seven regression tests and reference-solver comparisons, including a bounded maximum, a zero-pivot solution, unboundedness and invalid inputs.

```bash
python manage.py check
python manage.py test simplex
```

The initial CI run after correcting the validation code passed all seven tests.

## Reference validation

The test suite compares the custom solver with SciPy's HiGHS implementation on 60 deterministic bounded feasible LP cases: 30 generated problems, each tested for maximization and minimization (2, 3 and 5 variables). It checks nonnegativity, feasibility and objective agreement to an absolute and relative tolerance of 1e-7 for the objective. All comparisons passed in [GitHub Actions](https://github.com/aminegumi/linear-programming-solver/actions/runs/48316260910). This is validation of the tested domain, not a proof of universal correctness.

To reproduce the expanded suite:

```bash
python -m pip install -r requirements-dev.txt
python manage.py test simplex
```

## Known limitations
Negative right-hand sides are rejected rather than handled with a Phase I method. Further work includes numerical tolerances, anti-cycling safeguards, broader reference-solver coverage and testing of minimization and the browser UI.
