"""
MTZ and DL Model (Miller-Tucker-Zemlin, Desrochers and Laporte).

With lifted=True, the MTZ constraint (6) for the artist is replaced by the lifted
constraint (6') of Desrochers and Laporte.
"""

from gurobipy import Model as GurobiModel, GRB, quicksum as gurobi_quicksum


def build_model(dist, n, lifted=False):
    """
    Creates the MIP for the leapfrog tour with MTZ subtour elimination.

    If lifted=True, the MTZ constraint (6) is replaced by the lifted constraint.
    """
    # sets
    V = range(n + 1)     # all cities, 0 is the depot
    N = range(1, n + 1)  # all concert cities

    # define model
    model = GurobiModel("Leapfrog_Tour_Gurobi")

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
    # y[i] = position of city i in the artist's route
    x, y = {}, {}
    for i in N:
        x[i] = model.addVar(vtype=GRB.BINARY, name=f"x({i})")
        y[i] = model.addVar(vtype=GRB.INTEGER, lb=1, ub=n, name=f"y({i})")

    # (1) objective function: total distance of stage A, stage B and the artist
    model.setObjective(
        gurobi_quicksum(dist[i, j] * (u[i, j] + v[i, j] + w[i, j]) for (i, j) in dist),
        GRB.MINIMIZE)

    # (a) start and end at the depot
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

    # (b) every city is visited exactly once
    # (5) the artist leaves and enters every concert city exactly once
    for i in N:
        model.addConstr(gurobi_quicksum(w[i, j] for j in V if j != i) == 1)
        model.addConstr(gurobi_quicksum(w[j, i] for j in V if j != i) == 1)

    # (6) MTZ subtour elimination for the artist
    # (6') lifted (Desrochers and Laporte)
    for i in N:
        for j in N:
            if i != j:
                if lifted:
                    model.addConstr(y[i] - y[j] + n * w[i, j] + (n - 2) * w[j, i] <= n - 1)
                else:
                    model.addConstr(y[i] - y[j] + n * w[i, j] <= n - 1)

    # (c) stage assignment and leapfrogging
    for i in N:
        # (7) stage A leaves and enters city i, if the concert is played on stage A
        model.addConstr(gurobi_quicksum(u[i, j] for j in V if j != i) == x[i])
        model.addConstr(gurobi_quicksum(u[j, i] for j in V if j != i) == x[i])

        # (8) stage B leaves and enters city i, if the concert is played on stage B
        model.addConstr(gurobi_quicksum(v[i, j] for j in V if j != i) == 1 - x[i])
        model.addConstr(gurobi_quicksum(v[j, i] for j in V if j != i) == 1 - x[i])

    for i in N:
        for j in N:
            if i != j:
                # (9), (10) two consecutive concerts are played on different stages
                model.addConstr(x[i] + x[j] >= w[i, j])
                model.addConstr(x[i] + x[j] <= 2 - w[i, j])

                # (12), (13) link the stages to the artist: a stage moves forward
                # by at least two positions in the artist's route
                model.addConstr(y[i] - y[j] + (n + 1) * u[i, j] <= n - 1)
                model.addConstr(y[i] - y[j] + (n + 1) * v[i, j] <= n - 1)

    # (11) symmetry breaking: the first concert is played on stage A
    for j in N:
        model.addConstr(x[j] >= w[0, j])

    return model, u, v, w, x, y
