"""
DFJ Model (Dantzig-Fulkerson-Johnson).

- The DFJ constraints are added in the callback 'subtourelim' of 'dfj_subtour.py': 
at integer solutions as lazy constraints and, with the subtour cuts 'fractional',
also at the LP solution of every node.
"""

from gurobipy import Model as GurobiModel, GRB, quicksum as gurobi_quicksum


def build_model(dist, n):
    """
    Creates the MIP for the leapfrog tour with DFJ subtour elimination.
    
    The model has to be solved with the callback 'subtourelim' of 'dfj_subtour.py'.
    """
    # sets
    V = range(n + 1)     # all cities, 0 is the depot
    N = range(1, n + 1)  # all concert cities

    # define model
    model = GurobiModel("Leapfrog_Tour_DFJ_Gurobi")

    # define decision variables
    # u[i,j] = 1, if stage A travels directly from city i to city j; else 0
    # v[i,j] = 1, if stage B travels directly from city i to city j; else 0
    # w[i,j] = 1, if the artist travels directly from city i to city j; else 0
    u, v, w = {}, {}, {}
    for (i, j) in dist:
        u[i, j] = model.addVar(vtype=GRB.BINARY, name=f"u({i},{j})")
        v[i, j] = model.addVar(vtype=GRB.BINARY, name=f"v({i},{j})")
        w[i, j] = model.addVar(vtype=GRB.BINARY, name=f"w({i},{j})")

    # x[i] = 1, if the concert in city i is played on stage A; 0, if on stage B
    x = {}
    for i in N:
        x[i] = model.addVar(vtype=GRB.BINARY, name=f"x({i})")

    # (1) objective function: total distance of stage A, stage B and the artist
    model.setObjective(
        gurobi_quicksum(dist[i, j] * (u[i, j] + v[i, j] + w[i, j]) for (i, j) in dist),
        GRB.MINIMIZE)

    # (2)-(4) the artist and both stages leave and enter the depot exactly once
    # stage A
    model.addConstr(gurobi_quicksum(u[0, j] for j in N) == 1)
    model.addConstr(gurobi_quicksum(u[j, 0] for j in N) == 1)
    # stage B
    model.addConstr(gurobi_quicksum(v[0, j] for j in N) == 1)
    model.addConstr(gurobi_quicksum(v[j, 0] for j in N) == 1)
    # artist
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

    for i in N:
        # (7) stage A leaves and enters city i, if the concert is played on stage A
        model.addConstr(gurobi_quicksum(u[i, j] for j in V if j != i) == x[i])
        model.addConstr(gurobi_quicksum(u[j, i] for j in V if j != i) == x[i])

        # (8) stage B leaves and enters city i, if the concert is played on stage B
        model.addConstr(gurobi_quicksum(v[i, j] for j in V if j != i) == 1 - x[i])
        model.addConstr(gurobi_quicksum(v[j, i] for j in V if j != i) == 1 - x[i])

    # (9), (10) two consecutive concerts are played on different stages
    for i in N:
        for j in N:
            if i != j:
                model.addConstr(x[i] + x[j] >= w[i, j])
                model.addConstr(x[i] + x[j] <= 2 - w[i, j])

    # (14) linking constraints: if the artist travels i -> j -> k,
    # a stage travels directly from i to k
    for i in N:
        for j in N:
            for k in N:
                if i != j and j != k and k != i:
                    model.addConstr(u[i, k] + v[i, k] >= w[i, j] + w[j, k] - 1)

    # (11) symmetry breaking: the first concert is played on stage A
    for j in N:
        model.addConstr(x[j] >= w[0, j])

    return model, u, v, w, x
