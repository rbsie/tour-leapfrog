"""
QTSP Model (quadratic TSP).

- The DFJ constraints are added in the callback 'subtourelim' of
  'dfj_subtour.py', at integer or also at fractional solutions.
- The model is also used by QTSP+ ('qtsp_plus.py') with its own callback.
"""

from gurobipy import Model as GurobiModel, GRB, quicksum as gurobi_quicksum


def get_triple_costs(dist, n):
    """
    (21) Returns the cost c[i,j,k] of the artist travelling i -> j -> k for every
    triple of three different cities.
    """
    V = range(n + 1)  # all cities, 0 is the depot

    c = {}
    for i in V:
        for j in V:
            for k in V:
                if i == j or j == k or k == i:
                    continue
                if i == 0:
                    c[i, j, k] = 2 * dist[0, j] + dist[0, k]
                elif j == 0:
                    c[i, j, k] = 2 * dist[i, 0]
                else:
                    c[i, j, k] = dist[i, j] + dist[i, k]
    return c


def build_model(dist, n):
    """
    Creates the MIP for the leapfrog tour as a QTSP.

    QTSP is solved with the callback 'subtourelim' of 'dfj_subtour.py',
    QTSP+ with the callback of 'qtsp_plus.py'.
    """
    # sets
    V = range(n + 1)     # all cities, 0 is the depot
    N = range(1, n + 1)  # all concert cities

    # costs for three consecutive cities
    c = get_triple_costs(dist, n)

    # define model
    model = GurobiModel("Leapfrog_Tour_QTSP_Gurobi")

    # define decision variables
    # w[i,j] = 1, if the artist travels directly from city i to city j; else 0
    w = {}
    for (i, j) in dist:
        w[i, j] = model.addVar(vtype=GRB.BINARY, name=f"w({i},{j})")

    # z[i,j,k] = 1, if the artist travels i -> j -> k; else 0
    z = {}
    for (i, j, k) in c:
        z[i, j, k] = model.addVar(vtype=GRB.BINARY, name=f"z({i},{j},{k})")

    # (22) objective function: sum of the costs of all three consecutive cities
    model.setObjective(gurobi_quicksum(c[i, j, k] * z[i, j, k] for (i, j, k) in c), GRB.MINIMIZE)

    # (4) the artist leaves and enters the depot exactly once
    model.addConstr(gurobi_quicksum(w[0, j] for j in N) == 1)
    model.addConstr(gurobi_quicksum(w[j, 0] for j in N) == 1)

    # (5) the artist leaves and enters every concert city exactly once
    for i in N:
        model.addConstr(gurobi_quicksum(w[i, j] for j in V if j != i) == 1)
        model.addConstr(gurobi_quicksum(w[j, i] for j in V if j != i) == 1)

    # (15) subtour elimination for the artist, added in the callback (see
    # 'dfj_subtour.py', for QTSP+ 'qtsp_plus.py')
    model.Params.LazyConstraints = 1
    model._w = w  # artist variables, used in the callback
    model._z = z  # variables for three consecutive cities, used in the callback of QTSP+
    model._n = n  # number of concert cities, used in the callback

    # (23), (24) linking constraints: if the artist travels from i to j, there is
    # exactly one city k after j and exactly one city k before i
    for (i, j) in dist:
        model.addConstr(w[i, j] == gurobi_quicksum(z[i, j, k] for k in V if k != i and k != j))
        model.addConstr(w[i, j] == gurobi_quicksum(z[k, i, j] for k in V if k != i and k != j))

    return model, w, z
