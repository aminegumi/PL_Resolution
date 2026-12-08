# Linear Programming & Simplex Solver

Educational web application for exploring linear programming and the simplex tableau method with NumPy and Django.

## Mathematical scope
The initial tableau uses slack variables for constraints of the form Ax ≤ b with x ≥ 0 and a nonnegative right-hand side. The interface offers maximization and minimization; minimization behavior requires verification. A general Phase I feasibility algorithm is not implemented.

## Implementation
- [Algorithm](simplex/simplex_algorithm.py): initialization, pivot selection, minimum ratio test and tableau updates.
- [Django view](simplex/views.py): form handling and result formatting.
- templates/: input and results pages.

## Local setup (not yet verified in a clean environment)
```bash
python -m pip install django numpy
python manage.py migrate
python manage.py runserver
```
Use a virtual environment and pin tested dependency versions before release.

## Reference test case
Maximize 3x₁ + 2x₂ subject to x₁ + x₂ ≤ 4, x₁ ≤ 2, x₂ ≤ 3 and nonnegative variables. The mathematical optimum is x₁ = 2, x₂ = 2, objective = 10. This is an expected result, not a verified application run.

## Known limitations
Handle zero-pivot/initial-optimum cases, infeasibility, tolerances, cycling and invalid inputs. Add automated comparisons against SciPy and tests for edge cases before publishing performance claims.
