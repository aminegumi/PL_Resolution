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

    def test_negative_rhs_is_unsupported(self):
        with self.assertRaisesRegex(ValueError, "Phase I"):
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
