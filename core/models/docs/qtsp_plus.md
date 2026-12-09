# QTSP+ Model (QTSP with Branch-and-Cut)

The QTSP model with the branch-and-cut approach of Fischer et al. [1]. The solver starts with the
degree and linking constraints only, the DFJ constraints and all further inequalities are added in
the callback if they are violated.

## Sets and parameters
- $n$: number of concert cities (without the depot).
- $N = \lbrace 1, \dots, n \rbrace$: concert cities.
- $V = N \cup \lbrace 0 \rbrace$: all cities, where $0$ is the depot.
- $S$: subset of the cities $V$, used in the subtour elimination constraints and the additional
  inequalities.
- $d_{ij}$: distance from city $i$ to city $j$ in km, for $i, j \in V, \ i \neq j$.
- $c_{ijk}$: cost of visiting the cities $i \to j \to k$ in a row, defined in (21) (see
  [QTSP](qtsp.md)), for $i, j, k \in V, \ i \neq j \neq k \neq i$.

## Variables
- $w_{ij} \in \lbrace 0, 1 \rbrace$: $1$, if the artist travels directly from city $i$ to city $j$,
  else $0$, for $i, j \in V, \ i \neq j$.
- $z_{ijk} \in \lbrace 0, 1 \rbrace$: $1$, if the artist travels $i \to j \to k$, else $0$, for
  $i, j, k \in V, \ i \neq j \neq k \neq i$.

## Model

$$
\begin{aligned}
\min \quad & \sum_{i \in V} \sum_{j \in V \setminus \lbrace i \rbrace} \sum_{k \in V \setminus \lbrace i, j \rbrace} c_{ijk} \, z_{ijk} & & (22) \\
\text{s.t.} \quad & \sum_{j \in N} w_{0j} = 1, \quad \sum_{j \in N} w_{j0} = 1 & & (4) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} w_{ij} = 1, \quad \sum_{j \in V \setminus \lbrace i \rbrace} w_{ji} = 1 & \forall i \in N \quad & (5) \\
& \sum_{i \in S} \sum_{j \in S \setminus \lbrace i \rbrace} w_{ij} \leq |S| - 1 & \forall S \subsetneq V, \ 2 \leq |S| \leq n \quad & (15) \\
& w_{ij} = \sum_{k \in V \setminus \lbrace i, j \rbrace} z_{ijk} & \forall i, j \in V, \ i \neq j \quad & (23) \\
& w_{ij} = \sum_{k \in V \setminus \lbrace i, j \rbrace} z_{kij} & \forall i, j \in V, \ i \neq j \quad & (24)
\end{aligned}
$$

## Additional inequalities

$$
\begin{aligned}
& z_{ijk} + z_{kij} \leq w_{ij} & \forall i, j, k \in V, \ i \neq j \neq k \neq i \quad & (25) \\
& \sum_{i \in S} \sum_{j \in S \setminus \lbrace i \rbrace} w_{ij} - \sum_{i \in S} \sum_{j \in S \setminus \lbrace i \rbrace} \sum_{k \in S \setminus \lbrace i, j \rbrace} z_{ijk} \leq 1 & \forall S \subseteq V, \ |S| = 3 \quad & (26) \\
& \sum_{i \in S} \sum_{j \in S \setminus \lbrace i \rbrace} w_{ij} + \sum_{i \in S} \sum_{k \in S \setminus \lbrace i \rbrace} \sum_{j \in V \setminus S} z_{ijk} \leq |S| - 1 & \forall S \subseteq V, \ 2 \leq |S| < \tfrac{|V|}{2} \quad & (27)
\end{aligned}
$$

- (25), (26) are **Triangle inequalities**
- **Strengthened subtour elimination constraints (27):** strengthen the DFJ constraint (15) 
- (25) is valid for $|V| \geq 4$ and (27) for $|V| \geq 5$, so QTSP+ needs at least five cities
  (depot included).

## Branch-and-cut algorithm
Fischer et al. [1] solve the QTSP with the following branch-and-cut algorithm. The initial model
contains no subtour elimination constraints. At the LP solution of every node in the
branch-and-bound tree, violated inequalities are added as cutting planes:

1. **Subtour elimination constraints:** the DFJ constraint (15) for a set $S$ is equivalent to

   ```math
   \sum_{i \in S} \sum_{j \in V \setminus S} w_{ij} \geq 1 \qquad \forall S \subset V, \ 2 \leq |S| \leq n, \qquad (28)
   ```

   i.e. at least one trip of the artist leaves $S$. A set $S$ with the largest violation, i.e. with
   the smallest total value of the trips leaving $S$, can be found in polynomial time by computing a
   minimum cut. If the value of the minimum cut is less than one, the strengthened constraint (27)
   is added instead of the DFJ constraint.
2. **Cutting planes:** the triangle inequalities (25) and (26) and the strengthened subtour
   elimination constraints (27) for all sets with $|S| = 2$ are added by complete enumeration.

Gurobi differentiates between cutting planes and lazy constraints. Cutting planes are added at the
fractional LP solution of a node and only tighten the relaxation, while lazy constraints are added
at integer solutions and must be satisfied by every accepted solution. Subtours in integer solutions
can therefore only be eliminated via lazy constraints. We thus check both integer and fractional
solutions:

- **Integer solutions:** if there are subtours, the cut value of each subtour is zero, so no minimum
  cut has to be computed. For every subtour $S$, (27) is added as a lazy constraint for the one of
  $S$ and $V \setminus S$ with $2 \leq |S| < \tfrac{|V|}{2}$, or the DFJ constraint (15) if
  $|S| = \tfrac{|V|}{2}$.
- **Fractional solutions:** steps 1 and 2 as described. If less than one trip leaves $S$, (27) is
  added as a cutting plane for the one of $S$ and $V \setminus S$ with
  $2 \leq |S| < \tfrac{|V|}{2}$, or the DFJ constraint (15) if $|S| = \tfrac{|V|}{2}$.

## Separation with maximum flows
- **Support graph:** the directed trips are turned into undirected edges with
  $y_e := w_{ij} + w_{ji}$ for $e = \lbrace i, j \rbrace$, i.e. $y_e$ counts the trips of the artist
  between $i$ and $j$ in both directions. $\delta(S)$ is the set of edges with one end in $S$ and
  the other end in $V \setminus S$. Since every set is entered as often as it is left, DFJ becomes
  $\sum_{e \in \delta(S)} y_e \geq 2$, i.e. the value of the cut $(S, V \setminus S)$ is at least
  two.
- **Maximum flows:** the minimum cut $(S^*, V \setminus S^*)$ of the support graph is calculated via
  maximum flows.
- **Choice of the set:** if the value of the minimum cut is less than two, i.e. less than one trip
  leaves $S^*$, (27) is added for the one of $S^*$ and $V \setminus S^*$ with
  $2 \leq |S| < \tfrac{|V|}{2}$. If both have $\tfrac{|V|}{2}$ cities, DFJ is added instead.


## References
1. A. Fischer, F. Fischer, G. Jäger, J. Keilwagen, P. Molitor, I. Grosse.
   [Computational Recognition of RNA Splice Sites by Exact Algorithms for the Quadratic Traveling Salesman Problem](https://doi.org/10.3390/computation3020285).
