from unittest.mock import patch

from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase

from .simplex_algorithm import simplex
from .views import simplex_view


class SimplexTests(SimpleTestCase):
    def test_bounded_maximization(self):
        values, _, _ = simplex([3, 2], [[1, 1], [1, 0], [0, 1]], [4, 2, 3])
        self.assertAlmostEqual(values["x1"], 2)
        self.assertAlmostEqual(values["x2"], 2)

    def test_initial_optimum(self):
        values, iterations, _ = simplex([-1], [[1]], [2])
        self.assertEqual(values["x1"], 0)
        self.assertEqual(iterations, [])

    def test_unbounded(self):
        with self.assertRaisesRegex(ValueError, "unbounded"):
            simplex([1], [[-1]], [1])

    def test_negative_rhs_can_be_infeasible(self):
        from .simplex_algorithm import InfeasibleError
        with self.assertRaises(InfeasibleError):
            simplex([1], [[1]], [-1])

    def test_dimension_mismatch(self):
        with self.assertRaisesRegex(ValueError, "dimensions"):
            simplex([1, 2], [[1]], [2])

    def test_nonfinite_coefficients(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            simplex([float("nan")], [[1]], [2])

    def test_zero_pivot_view(self):
        request = RequestFactory().post("/", {
            "num_vars": "1", "num_constraints": "1", "c": "-1",
            "A1": "1", "b1": "2", "optimization_type": "max",
        })
        with patch("simplex.views.render", return_value=HttpResponse("ok")) as render:
            response = simplex_view(request)
        self.assertEqual(response.status_code, 200)
        context = render.call_args.args[2]
        self.assertEqual(context["objective_value"], 0)
        self.assertEqual(context["final_values"]["x1"], 0)


class ReferenceSolverTests(SimpleTestCase):
    def test_seeded_bounded_problems_against_highs(self):
        import numpy as np
        from scipy.optimize import linprog

        rng = np.random.default_rng(42)
        for dimension in (2, 3, 5):
            for case in range(10):
                # x <= upper bounds ensures boundedness; x=0 is feasible.
                upper = rng.uniform(1, 10, dimension)
                A = np.vstack([np.eye(dimension), rng.uniform(-2, 5, (4, dimension))])
                b = np.concatenate([upper, rng.uniform(1, 20, 4)])
                c = rng.uniform(-5, 5, dimension)
                for mode in ("max", "min"):
                    with self.subTest(dimension=dimension, case=case, mode=mode):
                        ref = linprog(-c if mode == "max" else c,
                                      A_ub=A, b_ub=b, bounds=(0, None), method="highs")
                        self.assertTrue(ref.success, ref.message)
                        values, _, _ = simplex(c, A, b, mode)
                        x = np.array([values[f"x{i+1}"] for i in range(dimension)])
                        self.assertTrue(np.all(x >= -1e-8))
                        self.assertTrue(np.all(A @ x <= b + 1e-8))
                        np.testing.assert_allclose(c @ x, -ref.fun if mode == "max" else ref.fun,
                                                   rtol=1e-7, atol=1e-7)

    def test_degenerate_feasible_case(self):
        values, _, _ = simplex([1, 1], [[1, 0], [0, 1], [1, 1]], [0, 2, 2])
        self.assertAlmostEqual(values["x1"], 0)
        self.assertAlmostEqual(values["x2"], 2)


class TwoPhaseTests(SimpleTestCase):
    def test_signed_rhs_and_mixed_constraints(self):
        values, trace, _ = simplex([2, 1], [[1,1], [-1,0], [0,1]], [3,-1,4],
                                    "min", senses=[">=","<=","<="])
        self.assertAlmostEqual(values["x1"], 1)
        self.assertAlmostEqual(values["x2"], 2)
        self.assertTrue(any(step["phase"] == "I" for step in trace))
        self.assertTrue(all(len(step["column_names"])+1 == step["tableau"].shape[1] for step in trace))

    def test_redundant_equalities_and_zero_rows(self):
        values, _, _ = simplex([1,2], [[1,1],[2,2],[0,0]], [3,6,0], senses=["=","=","="])
        self.assertAlmostEqual(values["x1"], 0)
        self.assertAlmostEqual(values["x2"], 3)

    def test_infeasible_and_unbounded_after_phase_one(self):
        from .simplex_algorithm import InfeasibleError, UnboundedError
        with self.assertRaises(InfeasibleError):
            simplex([1], [[1],[1]], [2,1], senses=[">=","<="])
        with self.assertRaises(UnboundedError):
            simplex([1], [[1]], [2], senses=[">="])

    def test_bland_cycling_example_and_budget(self):
        from .simplex_algorithm import IterationLimitError
        # Beale's classical cycling example.
        c = [10,-57,-9,-24]
        A = [[.5,-5.5,-2.5,9],[.5,-1.5,-.5,1],[1,0,0,0]]
        values, _, _ = simplex(c,A,[0,0,1])
        self.assertAlmostEqual(sum(c[i]*values[f"x{i+1}"] for i in range(4)),1)
        with self.assertRaises(IterationLimitError):
            simplex(c,A,[0,0,1],max_iterations=1)

    def test_mixed_reference_cases_against_highs(self):
        import numpy as np
        from scipy.optimize import linprog
        rng = np.random.default_rng(2027)
        count = 0
        for n in (2,3,5):
            for case in range(20):
                witness = rng.uniform(.5,5,n)
                upper = witness + rng.uniform(.5,3,n)
                lower = witness - rng.uniform(.1,.4,n)
                extra = rng.uniform(-3,3,(3,n))
                A = np.vstack([np.eye(n), -np.eye(n), extra, np.ones((1,n))])
                b = np.concatenate([upper, -lower, extra @ witness, [witness.sum()]])
                senses = ["<="]*(2*n) + [">=","<=","=","="]
                b[2*n] -= .3
                b[2*n+1] += .3
                c = rng.uniform(-5,5,n)
                ub, rhs, eq, erhs = [], [], [], []
                for row, bound, sense in zip(A,b,senses):
                    if sense == "=":
                        eq.append(row); erhs.append(bound)
                    else:
                        sign = 1 if sense == "<=" else -1
                        ub.append(sign*row); rhs.append(sign*bound)
                for mode in ("max","min"):
                    with self.subTest(n=n,case=case,mode=mode):
                        ref = linprog(-c if mode=="max" else c,A_ub=ub,b_ub=rhs,
                                      A_eq=eq,b_eq=erhs,bounds=(0,None),method="highs")
                        self.assertTrue(ref.success,ref.message)
                        values, _, _ = simplex(c,A,b,mode,senses=senses)
                        x = np.array([values[f"x{i+1}"] for i in range(n)])
                        np.testing.assert_allclose(np.array(eq)@x,erhs,atol=1e-7)
                        self.assertTrue(np.all(np.array(ub)@x <= np.array(rhs)+1e-7))
                        self.assertTrue(np.all(x>=-1e-8))
                        np.testing.assert_allclose(c@x,-ref.fun if mode=="max" else ref.fun,rtol=1e-7,atol=1e-7)
                        count += 1
        self.assertEqual(count,120)
        print("Mixed-constraint HiGHS comparisons passed: 120")

    def test_http_status_pages_and_invalid_input(self):
        for rhs, row, heading in [("-1","1","Problème irréalisable"),("1","-1","Problème non borné")]:
            result = self.client.post("/",{"num_vars":1,"num_constraints":1,"c":"1","A1":row,"b1":rhs,"optimization_type":"max"})
            self.assertContains(result,heading)
        result = self.client.post("/",{"num_vars":31,"num_constraints":1})
        self.assertContains(result,"Entrée invalide",status_code=400)
