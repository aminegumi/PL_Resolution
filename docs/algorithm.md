# Two-phase simplex

Normalize each negative right-hand side by multiplying the row by -1 and reversing its inequality. For a <= row add a positive slack; for >= subtract a surplus and add an artificial variable; for equality add an artificial variable.

Phase I maximizes the negative sum of artificial variables. Its optimum is zero if the original constraints are feasible (in exact arithmetic). A strictly negative optimum signals infeasibility. Zero-valued artificial basic variables are pivoted out or redundant rows removed before deleting artificial columns.

Phase II rebuilds the canonical objective using the surviving basis. Minimization is converted to maximization of the negated objective. Bland selects the smallest indexed improving variable and breaks minimum-ratio ties by the smallest indexed basic variable. If no eligible positive coefficient bounds improvement, the problem is unbounded (subject to numerical tolerance). A pivot budget or numerical inconsistency produces an inconclusive status rather than an optimum.

The returned objective is evaluated against the original coefficients. Final decision variables are checked against original constraints and the tableau objective. The trace is bounded in size and labels each phase and its actual columns. The algorithm is not a formal exact-arithmetic proof or a production-scale solver.

Example: minimize 2x1+x2, with x1+x2>=3, x1>=1, x2<=4, x>=0. The optimum is (1,2), objective 4. The original feasible-origin example has maximum 10 at (2,2).
