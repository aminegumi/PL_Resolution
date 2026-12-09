from django.shortcuts import render
from .simplex_algorithm import (simplex, InfeasibleError, UnboundedError,
                                IterationLimitError, NumericalError)


def simplex_view(request):
    if request.method != "POST":
        return render(request, "input_form.html")
    try:
        n, m = int(request.POST["num_vars"]), int(request.POST["num_constraints"])
        if not (1 <= n <= 30 and 1 <= m <= 30):
            raise ValueError("Dimensions must be between 1 and 30.")
        c = [float(v) for v in request.POST["c"].split(",")]
        A = [[float(v) for v in request.POST[f"A{i}"].split(",")] for i in range(1, m+1)]
        b = [float(request.POST[f"b{i}"]) for i in range(1, m+1)]
        senses = [request.POST.get(f"sense{i}", "<=") for i in range(1, m+1)]
        if len(c) != n or any(len(row) != n for row in A):
            raise ValueError("Coefficient count must match declared dimensions.")
        if any(abs(v) > 1e8 for v in [*c, *b, *(v for row in A for v in row)]):
            raise ValueError("Coefficient magnitude exceeds local demo limit (1e8).")
        mode = request.POST["optimization_type"]
        values, iterations, all_vars = simplex(c, A, b, mode, senses=senses)
        for step in iterations:
            step["basic_and_values"] = [
                (step["column_names"][col], step["tableau"][i+1, -1])
                for i, col in enumerate(step["basic_vars"])]
            step["non_basic_vars"] = [(name, 0.0) for name in step["non_basic_vars"]]
        context = {
            "final_values": {name: value for name, value in values.items() if name.startswith("x")},
            "iterations": iterations, "all_vars": all_vars,
            "objective_value": sum(coef * values[f"x{i+1}"] for i, coef in enumerate(c)),
            "trace_truncated": bool(iterations and iterations[-1]["trace_truncated"]),
        }
        return render(request, "results.html", context)
    except InfeasibleError:
        return render(request, "problem_status.html", {"heading": "Problème irréalisable",
            "message": "Aucun point ne satisfait toutes les contraintes."})
    except UnboundedError:
        return render(request, "problem_status.html", {"heading": "Problème non borné",
            "message": "La fonction objectif peut être améliorée sans limite."})
    except (IterationLimitError, NumericalError):
        return render(request, "problem_status.html", {"heading": "Résolution non concluante",
            "message": "Limite de calcul ou difficulté numérique. Aucun optimum n'est annoncé."})
    except (ValueError, KeyError, OverflowError):
        return render(request, "problem_status.html", {"heading": "Entrée invalide",
            "message": "Vérifiez les dimensions, les coefficients numériques finis et les contraintes."}, status=400)
