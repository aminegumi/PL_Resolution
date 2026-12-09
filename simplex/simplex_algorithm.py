"""Educational two-phase primal simplex for nonnegative decision variables.

NumPy tableau implementation; SciPy is used only in the reference tests.
"""
import numpy as np


class InfeasibleError(ValueError):
    """No feasible solution found in Phase I."""


class UnboundedError(ValueError):
    """Objective can improve without bound."""


class IterationLimitError(ValueError):
    """Pivot budget exhausted, not a mathematical classification."""


class NumericalError(ValueError):
    """Numerical checks failed; do not report an optimum."""


def simplex(c, A, b, optimization_type="max", *, senses=None,
            tolerance=1e-9, max_iterations=500, trace_limit=60):
    """Return (variable values, pivot snapshots, final column names).

    Supports <=, >= and = constraints, signed RHS and x >= 0.
    Snapshots carry their own column names because Phase I uses artificial
    variables that are removed before Phase II.
    """
    if optimization_type not in ("max", "min"):
        raise ValueError("Optimization type must be 'max' or 'min'.")
    c, A, b = (np.asarray(v, dtype=float) for v in (c, A, b))
    if c.ndim != 1 or b.ndim != 1 or not c.size or not b.size or A.shape != (b.size, c.size):
        raise ValueError("Inconsistent objective and constraint dimensions.")
    if not all(np.isfinite(v).all() for v in (c, A, b)):
        raise ValueError("All coefficients must be finite.")
    if not np.isfinite(tolerance) or tolerance <= 0 or max_iterations < 1 or trace_limit < 0:
        raise ValueError("Invalid numerical or iteration limits.")
    n, m = c.size, b.size
    senses = list(senses) if senses is not None else ["<="] * m
    if len(senses) != m or any(s not in ("<=", ">=", "=") for s in senses):
        raise ValueError("Invalid constraint senses.")
    original_A, original_b = A.copy(), b.copy()
    original_senses = senses[:]
    A, b = A.copy(), b.copy()
    for i in range(m):
        if b[i] < 0:
            A[i] *= -1
            b[i] *= -1
            senses[i] = {"<=": ">=", ">=": "<=", "=": "="}[senses[i]]

    names = [f"x{i+1}" for i in range(n)]
    extra = []
    basis = [-1] * m
    artificial = []
    for i, sense in enumerate(senses):
        if sense != "=":
            column = np.zeros(m)
            column[i] = 1 if sense == "<=" else -1
            if sense == "<=":
                basis[i] = len(names)
            names.append(f"e{i+1}")
            extra.append(column)
        if sense != "<=":
            column = np.zeros(m)
            column[i] = 1
            basis[i] = len(names)
            artificial.append(len(names))
            names.append(f"a{i+1}")
            extra.append(column)
    matrix = np.column_stack([A, *extra])
    tableau = np.zeros((m+1, len(names)+1))
    tableau[1:, :-1], tableau[1:, -1] = matrix, b
    iterations, pivots = [], 0

    def objective(cost):
        tableau[0, :-1] = -cost
        tableau[0, -1] = 0
        for row, col in enumerate(basis, 1):
            tableau[0] += cost[col] * tableau[row]
        if not np.isfinite(tableau).all():
            raise NumericalError("Nonfinite tableau.")

    def do_pivot(row, col, phase):
        nonlocal pivots
        if pivots >= max_iterations:
            raise IterationLimitError("Simplex iteration limit reached.")
        tableau[row] /= tableau[row, col]
        for other in range(tableau.shape[0]):
            if other != row:
                tableau[other] -= tableau[other, col] * tableau[row]
        basis[row-1] = col
        pivots += 1
        if not np.isfinite(tableau).all():
            raise NumericalError("Nonfinite tableau.")
        if np.any(tableau[1:, -1] < -10*tolerance):
            raise NumericalError("Pivot lost primal feasibility.")
        if len(iterations) < trace_limit:
            iterations.append({
                "phase": phase, "tableau": tableau.copy(), "basic_vars": basis[:],
                "non_basic_vars": [name for i, name in enumerate(names) if i not in basis],
                "column_names": names[:], "entering": names[col],
                "trace_truncated": False,
            })
        elif iterations:
            iterations[-1]["trace_truncated"] = True

    def optimize(phase):
        while True:
            # Bland: smallest indexed improving nonbasic variable.
            entering = next((j for j in range(len(names))
                             if j not in basis and tableau[0, j] < -tolerance), None)
            if entering is None:
                return
            eligible = [r for r in range(1, tableau.shape[0])
                        if tableau[r, entering] > tolerance]
            if not eligible:
                if phase == "I":
                    raise NumericalError("Unexpected unbounded Phase I tableau.")
                # An ignored tiny positive coefficient could still impose a finite bound.
                if np.any(tableau[1:, entering] > 0):
                    raise NumericalError("Positive pivot coefficient below numerical tolerance.")
                raise UnboundedError("Problem is unbounded.")
            ratios = {r: max(0.0, tableau[r, -1]) / tableau[r, entering] for r in eligible}
            minimum = min(ratios.values())
            # Exact minimum ratio; Bland resolves ties by smallest basic index.
            tied = [r for r in eligible if ratios[r] == minimum]
            leaving = min(tied, key=lambda r: basis[r-1])
            do_pivot(leaving, entering, phase)

    if artificial:
        cost = np.zeros(len(names))
        cost[artificial] = -1
        objective(cost)
        optimize("I")
        if tableau[0, -1] < -10*tolerance:
            raise InfeasibleError("Problem is infeasible (Phase I).")
        # Remove zero-valued artificial basics; discard redundant zero rows.
        row = 1
        while row < tableau.shape[0]:
            if basis[row-1] not in artificial:
                row += 1
                continue
            if abs(tableau[row, -1]) > 10*tolerance:
                raise NumericalError("Artificial variable did not vanish.")
            tableau[row, -1] = 0
            candidate = next((j for j in range(len(names))
                              if j not in artificial and j not in basis
                              and abs(tableau[row, j]) > tolerance), None)
            if candidate is not None:
                do_pivot(row, candidate, "I cleanup")
                row += 1
            else:
                nonartificial = [j for j in range(len(names)) if j not in artificial]
                if any(abs(tableau[row, j]) > tolerance for j in nonartificial):
                    raise NumericalError("Could not remove artificial basis.")
                tableau = np.delete(tableau, row, axis=0)
                basis.pop(row-1)
        keep = [j for j in range(len(names)) if j not in artificial]
        mapping = {old: new for new, old in enumerate(keep)}
        tableau = tableau[:, keep + [tableau.shape[1]-1]]
        basis = [mapping[j] for j in basis]
        names = [names[j] for j in keep]

    cost = np.zeros(len(names))
    cost[:n] = c if optimization_type == "max" else -c
    objective(cost)
    optimize("II")
    values = {name: 0.0 for name in names}
    for row, col in enumerate(basis, 1):
        value = float(tableau[row, -1])
        values[names[col]] = 0.0 if abs(value) <= tolerance else value
    x = np.array([values[f"x{i+1}"] for i in range(n)])
    residual = original_A @ x - original_b
    if not np.isfinite(residual).all() or not np.isfinite(c @ x) or np.any(x < -10*tolerance):
        raise NumericalError("Invalid final solution.")
    for i, sense in enumerate(original_senses):
        error = residual[i] if sense == "<=" else -residual[i] if sense == ">=" else abs(residual[i])
        if error > 10*tolerance * (1 + abs(original_b[i])):
            raise NumericalError("Final solution violates an original constraint.")
    if not np.isclose(cost[:n] @ x, tableau[0, -1], rtol=1e-7, atol=10*tolerance):
        raise NumericalError("Final objective disagrees with tableau.")
    return values, iterations, names
