"""
DFJ Subtour Elimination

The models DFJ, S and QTSP use the callback 'subtourelim' of this file. 
A set of cities S is a subtour if the artist travels within S without ever
leaving it. Such a subtour is cut off by the DFJ constraint (15): the artist
travels at most |S| - 1 times within S.

When the cuts are added:
- 'integer': only when Gurobi finds an integer solution (callback MIPSOL), as
  lazy constraints for the cycles of the solution
- 'fractional': also at the fractional LP solution of every node (callback
  MIPNODE), as cutting planes for the set S of a minimum cut (S, V \ S), if less
  than one trip leaves S

QTSP+ has its own subtour elimination in 'qtsp_plus.py'.
"""

import networkx as nx
from gurobipy import GRB, quicksum as gurobi_quicksum

# minimum violation of a cut on a fractional LP solution
CUT_TOL = 1e-4

# values below this are treated as 0 (gurobi may return very small values instead of 0)
ZERO_TOL = 1e-9


def add_dfj_cut_integer(model, S):
    """
    DFJ subtour elimination constraint (15) for the set of cities S, added as a
    lazy constraint at an integer solution.
    """
    model.cbLazy(gurobi_quicksum(model._w[i, j] for i in S for j in S if j != i)
                 <= len(S) - 1)


def add_dfj_cut_fractional(model, S):
    """
    DFJ subtour elimination constraint (15) for the set of cities S, added as a
    cutting plane at a fractional LP solution.

    S is the set of a minimum cut (S, V \ S) that less than one trip leaves.
    """
    model.cbCut(gurobi_quicksum(model._w[i, j] for i in S for j in S if j != i)
                <= len(S) - 1)
    

def get_disjoint_cycles(w_val, n):
    """
    Splits the trips of the integer solution w_val into its disjoint cycles.
    """
    # trips of the artist: each city has exactly one outgoing trip
    successor = {i: j for (i, j) in w_val if w_val[i, j] > 0.5}

    # start from any unvisited city and follow the trips until the cycle is closed
    unvisited = set(range(n + 1))
    cycles = []
    while unvisited:
        cycle = []
        current = next(iter(unvisited))
        while current in unvisited:
            unvisited.remove(current)
            cycle.append(current)
            current = successor[current]
        cycles.append(cycle)
    return cycles


def get_minimum_cut(w_val, n):
    """
    Finds a set S with the largest violation of DFJ in the fractional LP solution
    w_val by a minimum cut.

    1. Support graph: undirected, with capacity y[i,j] = w[i,j] + w[j,i] on every
       edge {i, j}. The cut value of a set S is twice the value of the trips
       leaving S, so less than one trip leaves S exactly if it is less than 2.
    2. Maximum flow from the depot 0 to every other city t. The smallest one is
       the value of a minimum cut (S, V \ S) with 0 in S.

    Returns the set S of the minimum cut (S, V \ S), which contains the depot, if
    its value is less than 2, else None.
    """
    V = range(n + 1)  # all cities, 0 is the depot

    # construct the support graph of the fractional solution w_val: one node per
    # city and one undirected edge {i, j} with capacity y = w[i,j] + w[j,i]
    graph = nx.Graph()
    graph.add_nodes_from(V)
    for i in V:
        for j in V:
            if i < j:  # every edge {i, j} only once
                y = w_val[i, j] + w_val[j, i]
                # edges with value (almost) 0 are skipped
                if y > ZERO_TOL:
                    graph.add_edge(i, j, weight=y)

    # maximum flow from the depot 0 to every other city t; the smallest one is the
    # value of a minimum cut (S, V \ S) with 0 in S
    min_flow, min_S = None, None
    for t in range(1, n + 1):
        flow_value, (S, _) = nx.minimum_cut(graph, 0, t, capacity="weight")
        if min_flow is None or flow_value < min_flow:
            min_flow, min_S = flow_value, S
    if min_flow >= 2 - CUT_TOL:
        return None  # at least one trip leaves every set

    # less than one trip leaves S; S and V \ S contain at least two cities, since
    # a single city has the cut value 2 (degree constraints)
    return set(min_S)


def configure(model, cuts="integer"):
    """
    Prepares a model for the callback 'subtourelim'.
    """
    if cuts not in ("integer", "fractional"):
        raise ValueError(f"Unknown subtour cuts '{cuts}', choose 'integer' or 'fractional'.")
    model._fractional = cuts == "fractional"
    model.Params.LazyConstraints = 1
    if model._fractional:
        model.Params.PreCrush = 1  # needed for cuts added with cbCut


def subtourelim(model, where):
    """
    Gurobi callback for the DFJ subtour elimination.

    - Integer solution (MIPSOL): the trips form disjoint cycles. If there are
      several, the DFJ constraint is added as a lazy constraint for every cycle.
    - Fractional LP solution of a node (MIPNODE, only with cuts='fractional'):
      for the set S of a minimum cut (S, V \ S), if less than one trip leaves S, 
      the DFJ constraint is added as a cutting plane.
    """
    n = model._n

    if where == GRB.Callback.MIPSOL:  # if gurobi found a new integer solution
        # get the values of the artist variables in the current solution
        w_val = model.cbGetSolution(model._w)

        # the trips form disjoint cycles; if there are several, each one is a subtour
        cycles = get_disjoint_cycles(w_val, n)
        if len(cycles) == 1:
            return  # one tour through all cities, no subtour
        if len(cycles) == 2:
            cycles = cycles[:1]  # both cycles give the same cut, one of them is enough

        for S in cycles:
            add_dfj_cut_integer(model, S)

    elif where == GRB.Callback.MIPNODE and model._fractional:
        if model.cbGet(GRB.Callback.MIPNODE_STATUS) != GRB.OPTIMAL:
            return  # the LP of the node is not solved to optimality

        # get the fractional values of the LP solution
        w_val = model.cbGetNodeRel(model._w)

        # add the DFJ constraint for the set S of the minimum cut, if its value is less than 2
        S = get_minimum_cut(w_val, n)
        if S is not None:
            add_dfj_cut_fractional(model, S)
