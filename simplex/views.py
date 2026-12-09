from django.shortcuts import render
from django.http import HttpResponse
from .simplex_algorithm import simplex

def simplex_view(request):
    # Vérifier si la requête est de type POST
    if request.method == 'POST':
        try:
            # Récupérer le nombre de variables et de contraintes depuis le formulaire
            num_vars = int(request.POST['num_vars'])
            num_constraints = int(request.POST['num_constraints'])
            
            if not (1 <= num_vars <= 30 and 1 <= num_constraints <= 30):
                return HttpResponse('Dimensions must be between 1 and 30.', status=400)

            # Convertir les coefficients de la fonction objectif en liste de floats
            c = list(map(float, request.POST['c'].split(',')))
            A = []
            b = []

            # Boucle pour récupérer les coefficients des contraintes et les valeurs du côté droit
            for i in range(1, num_constraints + 1):
                constraint_coeffs = request.POST[f'A{i}'].split(',')
                rhs_value = float(request.POST[f'b{i}'])
                A.append(list(map(float, constraint_coeffs)))
                b.append(rhs_value)

            if len(c) != num_vars or any(len(row) != num_vars for row in A):
                raise ValueError("The number of coefficients must match the declared number of variables.")

            # Récupérer le type d'optimisation (maximiser ou minimiser)
            optimization_type = request.POST['optimization_type']

            # Appel à la fonction simplex pour résoudre le problème
            final_values, iterations, all_vars = simplex(c, A, b, optimization_type)

            # Prétraiter chaque itération pour un affichage facilité
            for iteration in iterations:
                for i, row in enumerate(iteration['tableau']):
                    # Formater chaque cellule du tableau à deux décimales
                    iteration['tableau'][i] = list(map(lambda x: "{:.2f}".format(x), row))
                # Stocker les variables de base et leurs valeurs pour l'affichage
                iteration['basic_and_values'] = [
                    (all_vars[basic], iteration['tableau'][i + 1][-1])
                    for i, basic in enumerate(iteration['basic_vars'])
                ]
                # Gérer les variables hors base en assumant une valeur initiale de 0
                iteration['non_basic_vars'] = [
                    (var, 0.0) for var in iteration['non_basic_vars']
                ]
            # Calculate the objective directly, including zero-pivot solutions.
            final_values_filtered = {var: value for var, value in final_values.items() if var.startswith('x')}
            objective_value = sum(coefficient * final_values[f"x{i + 1}"] for i, coefficient in enumerate(c))

            # Créer le contexte pour le template
            context = {
                'final_values': final_values_filtered,
                'iterations': iterations,
                'all_vars': all_vars,
                'objective_value': objective_value
            }
            # Rendre la réponse en utilisant le template 'results.html'
            return render(request, 'results.html', context)
        except Exception as e:
            # Gérer les exceptions et renvoyer une réponse HTTP avec l'erreur
            return HttpResponse(f"Error processing the Simplex problem: {str(e)}")
    else:
        # Si la requête n'est pas POST, afficher le formulaire d'entrée
        return render(request, 'input_form.html')
