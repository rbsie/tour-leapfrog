"""
Comparison of all Models

Every run is logged and the results are saved in a JSON file:
- the complete Gurobi log of every instance and model is saved in
  'scripts/logs/<timestamp>_<cuts>/<cities>_<model>.log'
- the main results are saved in 'scripts/results/<timestamp>_<cuts>.json'

Usage: python scripts/compare_models.py
"""

import sys
import json
from datetime import datetime
from pathlib import Path

# make the project root importable (the models and the solver are in core/)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.data import read_cities
from core.solver import solve

# settings
DATASET = 'eras_cities_all.csv'
NUM_CITIES = [15, 20]  # number of cities including the depot
OPEN_TOUR = False  # True: open tour without a depot (a dummy depot is used)

TIME_LIMIT = 60 * 60  # seconds
MIP_GAP = None  # relative MIP gap at which Gurobi stops, e.g. 0.01 = 1 % (None: Gurobi default)

MIP_START = True  # True: the nearest neighbour route
IMPROVE_HEURISTIC = True  # True: 2-opt heuristic applied to every new solution of Gurobi

MODELS_PER_CUTS = {        # models solved with each setting of the subtour cuts
    'no_cuts': [],                   # available models: ['MTZ', 'DL'] (no subtour cuts needed)
    'integer': ['QTSP'],             # available models: ['DFJ', 'S', 'QTSP'],
    'fractional': ['QTSP', 'QTSP+'], # available models: ['DFJ', 'S', 'QTSP', 'QTSP+'],
}

# output folders
LOGS = Path(__file__).resolve().parent / 'logs'
RESULTS = Path(__file__).resolve().parent / 'results'


def round_or_none(value, digits=2):
    """Rounds a value for the result file, None (no solution found) stays None."""
    return None if value is None else round(value, digits)


def write_results(result_file, settings, results):
    """
    Writes the settings and the results to a JSON file.
    """
    lines = ['{']
    lines += [f'  {json.dumps(key)}: {json.dumps(value)},' for key, value in settings.items()]
    instances = []
    for instance, entries in results.items():
        values_of_instance = [f'      {json.dumps(key)}: {json.dumps(value, ensure_ascii=False)}'
                              for key, value in entries.items() if not isinstance(value, dict)]
        models = {key: value for key, value in entries.items() if isinstance(value, dict)}
        if not models:
            continue  # no model solved yet
        # pad the model names and every value to the same width, so the values form columns
        name_width = max(len(json.dumps(model)) for model in models) + 1
        keys = list(next(iter(models.values())))
        widths = {key: max(len(json.dumps(values[key])) for values in models.values())
                  for key in keys}
        rows = []
        for model, values in models.items():
            fields = []
            for i, key in enumerate(keys):
                value = json.dumps(values[key])
                comma = ',' if i < len(keys) - 1 else ''
                # text (status) is aligned left, numbers are aligned right
                if isinstance(values[key], str):
                    value = (value + comma).ljust(widths[key] + len(comma))
                else:
                    value = value.rjust(widths[key]) + comma
                fields.append(f'{json.dumps(key)}: {value}')
            rows.append(f'      {json.dumps(model) + ":":<{name_width}} {{'
                        + ' '.join(fields) + '}')
        instances.append(f'    {json.dumps(instance)}: {{\n'
                         + ',\n'.join(values_of_instance + rows) + '\n    }')
    lines.append('  "results": {\n' + ',\n'.join(instances) + '\n  }')
    lines.append('}')
    result_file.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def solve_instances(dataset, num_cities_list, models, time_limit, open_tour=False, mip_gap=None,
                    mip_start=False, improve_heuristic=False, subtour_cuts='integer'):
    """
    Solves every instance (the first k cities of the dataset) with every model, saves
    the Gurobi log of every solve and writes the results to a JSON file.
    
    With mip_start=True, every model gets the same nearest neighbour start route. With
    improve_heuristic=True, every new solution is improved with 2-opt.
    """
    cities_df = read_cities(dataset)
    if max(num_cities_list) > len(cities_df):
        raise SystemExit(f"'{dataset}' has only {len(cities_df)} cities.")

    # one log folder and one result file per run of the script
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    log_dir = LOGS / f'{timestamp}_{subtour_cuts}'
    log_dir.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(exist_ok=True)
    result_file = RESULTS / f'{timestamp}_{subtour_cuts}.json'

    # the same for all solves
    settings = {
        'dataset': dataset,
        'tour': 'open (no depot)' if open_tour else 'depot (first city)',
        'solver': 'Gurobi',
        'time_limit_s': time_limit,
        'mip_gap_%': None if mip_gap is None else 100 * mip_gap,
        'subtour_cuts': subtour_cuts,
        'mip_start': 'nearest neighbour' if mip_start else 'none',
        'improvement_heuristic': '2-opt' if improve_heuristic else 'none',
        'started': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }
    results = {}

    for num_cities in num_cities_list:
        # the first num_cities cities of the dataset, the first one is the depot
        instance = cities_df.head(num_cities).reset_index(drop=True)
        # the MIP start is the same for all models, it is saved once per instance
        results[f'{num_cities} cities'] = {'mip_start_km': None} if mip_start else {}

        for model_type in models:
            if model_type == 'QTSP+' and subtour_cuts != 'fractional':
                print(f"\n--- {num_cities} cities, model QTSP+ skipped "
                      "(only with subtour cuts 'fractional') ---")
                continue
            print(f"\n--- {num_cities} cities, model {model_type} ---")
            log_file = log_dir / f"{num_cities}_{model_type}.log"
            sol = solve(instance, open_tour=open_tour, timeout_sec=time_limit, mip_gap=mip_gap,
                        model_type=model_type, log_file=log_file, mip_start=mip_start,
                        improve_heuristic=improve_heuristic, subtour_cuts=subtour_cuts)

            gap = None if sol['gap'] is None else 100 * sol['gap']
            if mip_start:
                results[f'{num_cities} cities']['mip_start_km'] = round_or_none(sol['start_obj'])
            results[f'{num_cities} cities'][model_type] = {
                'status': sol['status'],
                'objective_km': round_or_none(sol['primal']),
                'time_s': round_or_none(sol['solve_time']),
                'gap_%': round_or_none(gap),
                'dual_km': round_or_none(sol['dual']),
                'nodes': sol['nodes'],
            }
            if improve_heuristic:
                results[f'{num_cities} cities'][model_type]['num_heuristic_improvements'] = \
                    sol['improvements']
            # the optimal route of the artist is saved once per instance (by the first model
            # that solves it)
            if (sol['status'] == 'optimal'
                    and 'optimal_route' not in results[f'{num_cities} cities']):
                results[f'{num_cities} cities']['optimal_route'] = sol['route_names']['Artist']
            write_results(result_file, settings, results)  # save after every solve

            primal = f"{sol['primal']:,.2f} km" if sol['primal'] is not None else "-"
            gap = f"{gap:.2f} %" if gap is not None else "-"
            print(f"Status: {sol['status']}, total distance: {primal}, gap: {gap}, "
                  f"time: {sol['solve_time']:.1f} s, nodes: {sol['nodes']}")
            if mip_start:
                print(f"Start route of the heuristic: {sol['start_obj']:,.2f} km")
            if improve_heuristic:
                print(f"Solutions improved by the heuristic: {sol['improvements']}")

    print(f"\nResults saved to {result_file}")
    print(f"Logs saved to {log_dir}")


if __name__ == '__main__':
    for cuts, models in MODELS_PER_CUTS.items():
        solve_instances(DATASET, NUM_CITIES, models, TIME_LIMIT, open_tour=OPEN_TOUR,
                        mip_gap=MIP_GAP, mip_start=MIP_START,
                        improve_heuristic=IMPROVE_HEURISTIC, subtour_cuts=cuts)
