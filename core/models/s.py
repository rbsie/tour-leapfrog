"""
S Model (one variable for both stages).

The DFJ constraints are added in the callback 'subtourelim' of 'dfj_subtour.py'.
"""

from gurobipy import Model as GurobiModel, GRB, quicksum as gurobi_quicksum

def build_model(dist, n):
    """
    Creates the MIP for the leapfrog tour with one variable for both stages.
    
    The model is solved with the callback 'subtourelim' of 'dfj_subtour.py'.
    """
    # sets
    V = range(n + 1)     # all cities, 0 is the depot
    N = range(1, n + 1)  # all concert cities

    # define model
    model = GurobiModel("Leapfrog_Tour_S_Gurobi")

    # define decision variables
    # w[i,j] = 1, if the artist travels directly from city i to city j; else 0
    # s[i,j] = 1, if one of the two stages travels directly from city i to city j; else 0
    w, s = {}, {}
    for (i, j) in dist:
        w[i, j] = model.addVar(vtype=GRB.BINARY, name=f"w({i},{j})")
        s[i, j] = model.addVar(vtype=GRB.BINARY, name=f"s({i},{j})")

    # (16) objective function: total distance of the artist and both stages
    model.setObjective(
        gurobi_quicksum(dist[i, j] * (w[i, j] + s[i, j]) for (i, j) in dist),
        GRB.MINIMIZE)

    # (4) the artist leaves and enters the depot exactly once
    model.addConstr(gurobi_quicksum(w[0, j] for j in N) == 1)
    model.addConstr(gurobi_quicksum(w[j, 0] for j in N) == 1)

    # (5) the artist leaves and enters every concert city exactly once
    for i in N:
        model.addConstr(gurobi_quicksum(w[i, j] for j in V if j != i) == 1)
        model.addConstr(gurobi_quicksum(w[j, i] for j in V if j != i) == 1)

    # (15) DFJ subtour elimination for the artist, added in 'subtourelim' (see 'dfj_subtour.py')
    model.Params.LazyConstraints = 1
    model._w = w  # artist variables, used in the callback
    model._n = n  # number of concert cities, used in the callback

    # (17) two trips of the stages leave the depot and two trips enter it
    model.addConstr(gurobi_quicksum(s[0, j] for j in N) == 2)
    model.addConstr(gurobi_quicksum(s[j, 0] for j in N) == 2)

    # (18) every concert city is entered and left exactly once by a stage
    for i in N:
        model.addConstr(gurobi_quicksum(s[i, j] for j in V if j != i) == 1)
        model.addConstr(gurobi_quicksum(s[j, i] for j in V if j != i) == 1)

    # (19) linking constraints: if the artist travels i -> j -> k,
    # a stage travels directly from i to k
    for i in N:
        for j in N:
            for k in N:
                if i != j and j != k and k != i:
                    model.addConstr(s[i, k] >= w[i, j] + w[j, k] - 1)

    return model, w, s
