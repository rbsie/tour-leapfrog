"""
Heuristics for the Leapfrog Tour

- Start heuristic (nearest neighbour): the next city k after the cities i -> j is
  the one with the smallest d(j, k) + d(i, k). The route is passed to the solver as a MIP start.
- Improvement heuristic (2-opt): reverses a part of the order as long as this
  reduces the total distance. It is applied to every new solution of Gurobi in
  the callback.
"""

from gurobipy import GRB


def total_distance(order, dist):
    """
    Returns the total distance of the artist and both stages for an order of the concert cities.
    """
    artist  = [0] + order + [0]
    stage_a = [0] + order[0::2] + [0]
    stage_b = [0] + order[1::2] + [0]

    total_distance = 0
    for route in (artist, stage_a, stage_b):
        for k in range(len(route) - 1):
            total_distance += dist[route[k], route[k + 1]]
    return total_distance

def nearest_neighbour(dist, n):
    """
    Start heuristic: returns the nearest neighbour route. 
    The tour starts at the depot and first visits the city closest to it.
    The next city k after i -> j is chosen such that d(j, k) + d(i, k) is minimal.
    """
    artist = 0
    stage = 0
    unvisited = set(range(1, n + 1))
    order = []

    while unvisited:
        next_city = min(unvisited, key=lambda c: dist[artist, c] + dist[stage, c])
        order.append(next_city)
        unvisited.remove(next_city)
        # the stage moves to the city where the artist was, and the artist goes to the next city
        stage, artist = artist, next_city

    route = [0] + order + [0]
    return route, total_distance(order, dist)


def two_opt(order, dist):
    """
    Improvement heuristic: reverses the part order[a:b] of the order of the concert
    cities as long as this reduces the total distance of the artist and both stages.
    """
    best_distance = total_distance(order, dist)
    n = len(order)
    improved = True
    while improved:
        improved = False
        # try every segment order[start:end] with at least 2 cities
        for start in range(n - 1):
            for end in range(start + 2, n + 1):
                candidate = order[:start] + order[start:end][::-1] + order[end:]
                distance = total_distance(candidate, dist)
                if distance < best_distance:
                    order = candidate
                    best_distance = distance
                    improved = True
    return order


def get_start_values(model_type, variables, route):
    """
    Returns the values of all variables of a model for a route of the artist
    [0, ..., 0] as a list of (variable, value), to pass it to the solver as a MIP start.
    """
    concerts = route[1:-1]      # route without the depot
    cities_a = concerts[0::2]   # every second concert, starting with the first
    cities_b = concerts[1::2]   # every second concert, starting with the second

    def get_trips(route):
        """
        Returns the set of all trips (i, j) of a route.
        """
        trips = set()
        for k in range(len(route) - 1):
            trips.add((route[k], route[k + 1]))
        return trips

    artist = get_trips(route)
    stage_a = get_trips([0] + cities_a + [0])
    stage_b = get_trips([0] + cities_b + [0])

    # a variable is 1 if the trip is part of the route, else 0
    values = []
    if model_type in ("MTZ", "DL", "DFJ"):
        u, v, w, x = variables[:4]
        for (i, j) in w:
            values.append((u[i, j], int((i, j) in stage_a)))
            values.append((v[i, j], int((i, j) in stage_b)))
            values.append((w[i, j], int((i, j) in artist)))
        for i in x:
            values.append((x[i], int(i in cities_a)))
        if model_type in ("MTZ", "DL"):
            y = variables[4]
            for i in y:
                values.append((y[i], concerts.index(i) + 1))  # position of city i

    elif model_type == "S":
        w, s_var = variables
        for (i, j) in w:
            values.append((w[i, j], int((i, j) in artist)))
            values.append((s_var[i, j], int((i, j) in stage_a or (i, j) in stage_b)))

    else:  # QTSP, QTSP+
        w, z = variables
        for (i, j) in w:
            values.append((w[i, j], int((i, j) in artist)))
        for (i, j, k) in z:
            # the artist travels i -> j -> k
            values.append((z[i, j, k], int((i, j) in artist and (j, k) in artist)))

    return values


def init_improvement(model, model_type, variables, dist, n):
    """
    Saves the data that 'improve_solution' needs in the model, since Gurobi only passes
    the model to the callback.
    """
    # variables w of the artist
    if model_type in ("MTZ", "DL", "DFJ"):
        w = variables[2]
    else:
        w = variables[0]

    model._improve = {
        'model_type': model_type,
        'variables': variables,
        'w': w,
        'dist': dist,
        'n': n,         # number of concert cities
        'seen': set(),  # orders that were already improved
        'count': 0      # number of improved solutions passed to Gurobi
    }


def improve_solution(model):
    """
    Improvement heuristic, called in the Gurobi callback when a new integer solution is
    found (MIPSOL): reads the route of the artist, improves it with the 2-opt heuristic
    and passes the improved solution to Gurobi with cbSetSolution, if it is shorter than 
    the best solution found so far.
    """
    info = model._improve
    w = info['w']

    # route of the artist, following the trips from the depot
    values = model.cbGetSolution(w)
    successor = {}
    for (i, j) in w:
        if values[i, j] > 0.5:
            successor[i] = j
    order = []
    city = successor[0]
    while city != 0 and len(order) <= info['n']:
        order.append(city)
        city = successor[city]
    if len(order) != info['n']:
        return  # the artist forms subtours, the lazy constraints cut off this solution

    # every order is improved only once (an improved solution is reported to the callback again)
    if tuple(order) in info['seen']:
        return
    info['seen'].add(tuple(order))

    improved = two_opt(order, info['dist'])
    cost = total_distance(improved, info['dist'])
    best = min(model.cbGet(GRB.Callback.MIPSOL_OBJ), model.cbGet(GRB.Callback.MIPSOL_OBJBST))
    if cost < best:
        info['seen'].add(tuple(improved))
        start = get_start_values(info['model_type'], info['variables'], [0] + improved + [0])
        for var, value in start:
            model.cbSetSolution(var, value)
        info['count'] += 1
