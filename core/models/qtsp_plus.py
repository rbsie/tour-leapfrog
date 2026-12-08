"""
QTSP+ Model (QTSP with the branch-and-cut approach of Fischer et al. 2015).

- Only available with the subtour cuts 'fractional'.
- Needs at least five cities (depot included).
- The subtours at fractional solutions are found with maximum flows.
"""

from itertools import combinations, permutations
from gurobipy import GRB, quicksum as gurobi_quicksum
from core.models import qtsp
from core.models.dfj_subtour import get_disjoint_cycles, get_minimum_cut, add_dfj_cut_integer, \
    add_dfj_cut_fractional, CUT_TOL, ZERO_TOL


def get_valid_set_strengthened_cut(S, n):
    """
    Returns the smaller set T of S and V \ S (cities 0, ..., n), for which the
    strengthened subtour elimination constraint (27) is valid
    (2 <= |T| < (n + 1) / 2), or None if S and V \ S have the same size.
    """
    T = set(S)
    complement = set(range(n + 1)) - T
    if len(T) < len(complement):
        return T
    if len(complement) < len(T):
        return complement
    return None


def add_strengthened_cut_integer(model, S):
    """
    Strengthened subtour elimination constraint (27) for the set of cities S,
    added as a lazy constraint at an integer solution.

    Called by 'separate_subtours_integer', where S is a subtour or the union of
    the other subtours, so no trip leaves S and (27) is violated.
    """
    complement_S = set(range(model._n + 1)) - set(S)  # V \ S
    model.cbLazy(gurobi_quicksum(model._w[i, j] for i in S for j in S if j != i)
                 + gurobi_quicksum(model._z[i, j, k]
                                   for i in S for k in S if k != i for j in complement_S)
                 <= len(S) - 1)


def add_strengthened_cut_fractional(model, S):
    """
    Strengthened subtour elimination constraint (27) for the set of cities S,
    added as a cutting plane at a fractional LP solution.

    Called by 'separate_subtours_fractional', where S is a set of a minimum cut
    (S, V \ S) that less than one trip leaves. By the degree constraints, more than |S| - 1
    trips then lie within S, so (27) is violated.
    """
    complement_S = set(range(model._n + 1)) - set(S)  # V \ S
    model.cbCut(gurobi_quicksum(model._w[i, j] for i in S for j in S if j != i)
                + gurobi_quicksum(model._z[i, j, k]
                                  for i in S for k in S if k != i for j in complement_S)
                <= len(S) - 1)


def separate_subtours_integer(model, w_val):
    """
    Subtour elimination constraints for the integer solution w_val, added as lazy
    constraints.

    Since w_val is integer, the trips form disjoint cycles, and if there are
    several, each one is a subtour. No trip leaves a subtour S, so (S, V \ S) is a
    minimum cut with value 0, and no maximum flow is needed to find it.

    For every subtour S, the strengthened cut (27) is added for the one of S and
    V \ S with 2 <= |S| < |V| / 2, or the DFJ constraint (15) if both have
    |V| / 2 cities.
    """
    n = model._n
    cycles = get_disjoint_cycles(w_val, n)
    if len(cycles) == 1:
        return  # one tour through all cities, no subtour
    if len(cycles) == 2:
        cycles = cycles[:1]  # both cycles give the same cut, one of them is enough

    for S in cycles:
        T = get_valid_set_strengthened_cut(S, n)
        if T is None:  # S and V \ S have the same size
            add_dfj_cut_integer(model, S)
        else:
            add_strengthened_cut_integer(model, T)


def separate_subtours_fractional(model, w_val):
    """
    Subtour elimination constraint for the fractional LP solution w_val, added as
    a cutting plane.

    A set S with the largest violation of DFJ is found by a minimum cut, computed
    with maximum flows. If less than one trip leaves S, the strengthened cut (27)
    is added for the one of S and V \ S with 2 <= |S| < |V| / 2, or the DFJ
    constraint (15) if both have |V| / 2 cities. Since finding a maximally
    violated (27) is NP-hard (Fischer et al. 2015), this is a heuristic
    separation of (27).
    """
    n = model._n
    S = get_minimum_cut(w_val, n)
    if S is None:
        return  # at least one trip leaves every set, no violated subtour constraint

    T = get_valid_set_strengthened_cut(S, n)
    if T is None:  # S and V \ S have the same size
        add_dfj_cut_fractional(model, S)
    else:
        add_strengthened_cut_fractional(model, T)


def separate_cuts(model, w_val, z_val):
    """
    Separates (25), (26) and (27) with |S| = 2 on the fractional LP solution w_val,
    z_val by complete enumeration and adds all violated ones as cutting planes.
    """
    n = model._n
    w, z = model._w, model._z

    w_pos = {a: val for a, val in w_val.items() if val > ZERO_TOL}

    # (25) for all pairwise distinct i, j, k
    # by the linking constraints (23), (24), z[i,j,k] and z[k,i,j] are at most w[i,j],
    # so (25) can only be violated if w[i,j] > 0 (complete enumeration over positive trips w[i,j])
    for (i, j) in w_pos:
        for k in range(n + 1):
            if k != i and k != j and z_val[i, j, k] + z_val[k, i, j] > w_val[i, j] + CUT_TOL:
                model.cbCut(z[i, j, k] + z[k, i, j] <= w[i, j])

    # (26) for all S = {i, j, k}: the trips within S minus the triples within S are
    # at most 1, added if violated (complete enumeration)
    for S in combinations(range(n + 1), 3):
        if (sum(w_val[a] for a in permutations(S, 2))
                - sum(z_val[t] for t in permutations(S, 3)) > 1 + CUT_TOL):
            model.cbCut(gurobi_quicksum(w[a] for a in permutations(S, 2))
                        - gurobi_quicksum(z[t] for t in permutations(S, 3)) <= 1)

    # (27) for all sets with |S| = 2: the trips within S plus the triples that leave S for
    # one city j and return are at most 1, added if violated (complete enumeration)
    for (i, k) in combinations(range(n + 1), 2):
        outside = [j for j in range(n + 1) if j != i and j != k]
        if (w_val[i, k] + w_val[k, i]
                + sum(z_val[i, j, k] + z_val[k, j, i] for j in outside) > 1 + CUT_TOL):
            model.cbCut(w[i, k] + w[k, i]
                        + gurobi_quicksum(z[i, j, k] + z[k, j, i] for j in outside) <= 1)


def callback(model, where):
    """
    Gurobi callback of QTSP+.

    - Integer solution (MIPSOL): for every subtour, the strengthened cut (27) or
      the DFJ constraint is added as a lazy constraint.
    - Fractional LP solution of a node (MIPNODE): if less than one trip leaves
      the set S of a minimum cut, the strengthened cut (27) or the DFJ constraint
      is added, and the cutting planes (25), (26) and (27) with |S| = 2.
    """
    if where == GRB.Callback.MIPSOL:  # if gurobi found a new integer solution
        # get the values of the artist variables in the current solution
        w_val = model.cbGetSolution(model._w)
        separate_subtours_integer(model, w_val)

    elif where == GRB.Callback.MIPNODE:
        if model.cbGet(GRB.Callback.MIPNODE_STATUS) != GRB.OPTIMAL:
            return  # the LP of the node is not solved to optimality

        # get the fractional values of the LP solution
        w_val = model.cbGetNodeRel(model._w)
        z_val = model.cbGetNodeRel(model._z)

        # strengthened cut or DFJ constraint for the minimum cut
        separate_subtours_fractional(model, w_val)

        # cutting planes (25), (26) and (27) with |S| = 2
        separate_cuts(model, w_val, z_val)


def build_model(dist, n):
    """
    Creates the MIP for the leapfrog tour as QTSP+: the QTSP model of
    'qtsp.py', solved with the callback 'callback' of this file.
    """
    # (25) is only valid for at least four and (27) for at least five cities (depot included)
    if n + 1 < 5:
        raise ValueError(f"QTSP+ needs at least 5 cities (depot included), got {n + 1}.")
    model, w, z = qtsp.build_model(dist, n)
    model.ModelName = "Leapfrog_Tour_QTSP_plus_Gurobi"
    model.Params.LazyConstraints = 1  # needed for cuts added with cbLazy
    model.Params.PreCrush = 1         # needed for cuts added with cbCut
    return model, w, z
