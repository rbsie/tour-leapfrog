"""
Solver for the MIP Model

Solves the leapfrog tour model with Gurobi and reconstructs the
routes of the artist and both stages. 

Optionally, a start heuristic and an improvement heuristic can be used.
"""

from core.data import get_city_data, add_dummy_depot_to_distances
from gurobipy import GRB
from core.models import mtz, dfj, s, qtsp, qtsp_plus
from core.models.dfj_subtour import subtourelim, configure
from core.heuristic import nearest_neighbour, get_start_values, init_improvement, improve_solution

# models that can be selected
MODELS = {
    "MTZ": mtz,
    "DL": mtz,
    "DFJ": dfj,
    "S": s,
    "QTSP": qtsp,
    "QTSP+": qtsp_plus
}

# extra arguments for building a model: DL is the MTZ model with the lifted constraint (6')
BUILD_ARGS = {"DL": {"lifted": True}}

# models with subtour elimination in the callback
CALLBACK_MODELS = ("DFJ", "S", "QTSP", "QTSP+")

# names of the Gurobi status codes
GUROBI_STATUS = {
    GRB.OPTIMAL: "optimal",
    GRB.TIME_LIMIT: "timelimit",
    GRB.INFEASIBLE: "infeasible"
}

def get_route(var, depot=0):
    """
    Reconstructs a route, i.e. a list of city indices, starting and ending at the depot,
    from the arc variables.
    """
    # save the succeeding city for each city in a dictionary
    # successor[i] = j, if ``var`` (u, v, or w) is 1 for the edge (i, j)
    successor = {}
    for (i, j) in var:
        if round(var[i, j].X) == 1:
            successor[i] = j

    # reconstruct the route starting from the depot
    route = [depot]
    next_city = successor[depot]

    # follow the successors until we return to the depot
    while next_city != depot:
        route.append(next_city)
        next_city = successor[next_city]

    # go back to the depot
    route.append(depot)
    return route


def get_stage_trips(var, model_type):
    """
    Returns the trips (i, j) of both stages for the models 'S', 'QTSP' and 'QTSP+',
    where the model does not say which stage travels.
    """
    trips = []
    if model_type == "S":
        # s[i,j] = 1, if one of the two stages travels from city i to city j
        for (i, j) in var:
            if round(var[i, j].X) == 1:
                trips.append((i, j))
    elif model_type in ("QTSP", "QTSP+"):
        # z[i,j,k] = 1, if the artist travels i -> j -> k
        for (i, j, k) in var:
            if round(var[i, j, k].X) == 1:
                if j == 0:
                    # depot in the middle: the stage of the last city i returns to
                    # the depot and the stage of the first city k leaves it
                    trips.append((i, 0))
                    trips.append((0, k))
                else:
                    trips.append((i, k))  # the stage of city i skips city j
    return trips


def get_stage_routes(stage_trips, artist_route, depot=0):
    """
    Splits the trips of both stages into two routes by following the two trips
    that leave the depot. Stage A is the stage that plays the first concert.
    """
    # successor[i] = j, if a stage travels from concert city i to city j
    successor = {}
    starts = []  # the two cities that the stages travel to from the depot
    for (i, j) in stage_trips:
        if i == depot:
            starts.append(j)
        else:
            successor[i] = j

    routes = []
    for start in starts:
        route = [depot, start]
        next_city = successor[start]
        # follow the successors until we return to the depot
        while next_city != depot:
            route.append(next_city)
            next_city = successor[next_city]
        route.append(depot)
        routes.append(route)

    # the stage that plays the first concert of the artist is stage A
    if routes[0][1] == artist_route[1]:
        return routes[0], routes[1]
    return routes[1], routes[0]


def get_route_length(route, distances):
    """
    Returns the length of a route in km.
    """
    length = 0
    for k in range(len(route) - 1):
        length += distances[route[k], route[k + 1]]
    return length


def get_route_names(routes, city_names):
    """
    Returns the names of the cities in the order of the route, for the artist and both stages.
    """
    route_names = {}
    for party, route in routes.items():
        route_names[party] = []
        for i in route:
            route_names[party].append(city_names[i])
    return route_names


def get_callback(model_type, improve_heuristic):
    """
    Returns the Gurobi callback of a model: the DFJ subtour elimination of
    'core/models/dfj_subtour.py' (DFJ, S, QTSP), the callback of
    'core/models/qtsp_plus.py' (QTSP+) and, if improve_heuristic is True, the
    improvement heuristic.
    None if the model needs no callback (MTZ and DL without the improvement heuristic).
    """
    if model_type not in CALLBACK_MODELS and not improve_heuristic:
        return None

    def callback(model, where):
        if model_type == "QTSP+":
            qtsp_plus.callback(model, where)
        elif model_type in CALLBACK_MODELS:
            subtourelim(model, where)
        if improve_heuristic and where == GRB.Callback.MIPSOL:
            improve_solution(model)
    return callback


def solve(cities_df, open_tour=False, timeout_sec=60, mip_gap=None, model_type="MTZ",
          log_file=None, mip_start=False, improve_heuristic=False, subtour_cuts="integer"):
    """
    Builds and solves the leapfrog tour model. 
    
    Args:
        cities_df: DataFrame with the cities
        open_tour: If True, the tour is open (i.e. a dummy depot is used)
        model_type: "MTZ", "DL", "DFJ", "S", "QTSP" or "QTSP+"
        timeout_sec: Time limit for the solver in seconds
        mip_gap: Optional MIP gap for the solver (e.g., 0.05 for 5%)
        log_file: Optional path of a file to which the solver writes its log
        mip_start: If True, the nearest neighbor heuristic is used as an inital solution
        improve_heuristic: If True, every new integer solution is improved with the 2-opt heuristic
        subtour_cuts: 'integer' (subtour cuts only at integer solutions) or 'fractional'
            (also at the fractional LP solution of every node), for DFJ, S and QTSP;
            QTSP+ is only available with 'fractional', MTZ and DL have no subtour cuts ('no_cuts')
    """
    # city data
    num_cities, city_names, distances = get_city_data(cities_df)

    if open_tour:
        # dummy depot as index 0; the concert cities are index 1, ..., num_cities
        # adds dummy depot (index 0) with distance 0 to all cities
        dist_model = add_dummy_depot_to_distances(distances, num_cities)
        n = num_cities # number of concert cities (without the dummy depot)
    else:
        # the first city is the depot (index 0); the concert cities are index 1, ..., num_cities - 1
        dist_model = distances
        n = num_cities - 1 # number of concert cities (without the depot)

    if model_type == "QTSP+" and subtour_cuts != "fractional":
        raise RuntimeError("The model 'QTSP+' is only available with the subtour cuts "
                           "'fractional'.")
    if model_type in ("DFJ", "S", "QTSP") and subtour_cuts == "no_cuts":
        raise RuntimeError(f"The model '{model_type}' needs the subtour cuts 'integer' or "
                           "'fractional'.")

    # start route of the nearest neighbour heuristic
    if mip_start:
        start_route, start_obj = nearest_neighbour(dist_model, n)
    else:
        start_route, start_obj = (None, None)

    # build model
    model, *variables = MODELS[model_type].build_model(
        dist_model, n, **BUILD_ARGS.get(model_type, {}))

    # DFJ subtour elimination in the callback (QTSP+ is set up in 'qtsp_plus.py')
    if model_type in ("DFJ", "S", "QTSP"):
        configure(model, cuts=subtour_cuts)

    # set timeout
    model.setParam("TimeLimit", timeout_sec)
    if log_file is not None:
        model.setParam("LogFile", str(log_file))
    if mip_gap is not None:
        model.setParam("MIPGap", mip_gap)
    if mip_start:
        for var, value in get_start_values(model_type, variables, start_route):
            var.Start = value

    # data for the improvement heuristic in the callback
    if improve_heuristic:
        init_improvement(model, model_type, variables, dist_model, n)

    # start solver, the models in CALLBACK_MODELS add the subtour elimination constraints
    # in the callback
    callback = get_callback(model_type, improve_heuristic)
    if callback is None:
        model.optimize()
    else:
        model.optimize(callback)

    # get results
    status = GUROBI_STATUS.get(model.Status, f"code {model.Status}")
    # Gurobi may return "optimal" when the MIP gap is below 'mip_gap' but still not "zero" (> 1e-4)
    if status == "optimal" and model.MIPGap > 1e-4:
        status = "gaplimit"

    # the dual bound also exists if no solution was found (not if the model is infeasible)
    try:
        dual = model.ObjBound
    except Exception:
        dual = None

    results = {
        'status': status,
        'primal': None,  # total distance in km
        'dual': dual,
        'gap': None,
        'solve_time': model.Runtime,
        'nodes': int(model.NodeCount),
        'start_obj': start_obj,
        'improvements': model._improve['count'] if improve_heuristic else None,
        'routes': None,
        'route_names': None,
        'route_lengths': None
    }

    # no solution was found
    if model.SolCount == 0:
        return results

    # reconstruct the routes
    if model_type in ("MTZ", "DL", "DFJ"):
        # separate variables u and v for stage A and stage B
        u, v, w = variables[0], variables[1], variables[2]
        routes = {
            'Artist': get_route(w),
            'Stage A': get_route(u),
            'Stage B': get_route(v)
        }
    else:
        # one variable for both stages (s) or for three consecutive cities (z)
        w, stage_var = variables[0], variables[1]
        artist_route = get_route(w)
        stage_trips = get_stage_trips(stage_var, model_type)
        route_A, route_B = get_stage_routes(stage_trips, artist_route)
        routes = {
            'Artist': artist_route,
            'Stage A': route_A,
            'Stage B': route_B
        }

    route_lengths = {}
    for party, route in routes.items():
        route_lengths[party] = get_route_length(route, dist_model)

    # open tour: remove the dummy depot and shift back to the cities of cities_df
    if open_tour:
        for party, route in routes.items():
            routes[party] = [i - 1 for i in route if i != 0]

    results['primal'] = model.ObjVal
    results['gap'] = model.MIPGap
    results['routes'] = routes
    results['route_names'] = get_route_names(routes, city_names)
    results['route_lengths'] = route_lengths
    return results
