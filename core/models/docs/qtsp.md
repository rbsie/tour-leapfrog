# QTSP Model (Quadratic TSP)

The problem as a quadratic travelling salesman problem. The routes of both stages follow from the
artist's route, so the total distance only depends on which three cities the artist visits in a row.
The model has no variables for the stages.

## Sets and parameters
- $n$: number of concert cities (without the depot).
- $N = \lbrace 1, \dots, n \rbrace$: concert cities.
- $V = N \cup \lbrace 0 \rbrace$: all cities, where $0$ is the depot.
- $S$: subset of the cities $V$, used in the subtour elimination constraints.
- $d_{ij}$: distance from city $i$ to city $j$ in km, for $i, j \in V, \ i \neq j$.
- $c_{ijk}$: cost of visiting the cities $i \to j \to k$ in a row, defined in (21), for
  $i, j, k \in V, \ i \neq j \neq k \neq i$.

## Variables
- $w_{ij} \in \lbrace 0, 1 \rbrace$: $1$, if the artist travels directly from city $i$ to city $j$,
  else $0$, for $i, j \in V, \ i \neq j$.
- $z_{ijk} \in \lbrace 0, 1 \rbrace$: $1$, if the artist travels $i \to j \to k$, else $0$, for
  $i, j, k \in V, \ i \neq j \neq k \neq i$.

## The quadratic TSP
In the QTSP, a cost $c_{ijk}$ is paid for every three cities $i \to j \to k$ that the tour visits in
a row. With

$$
c_{ijk} :=
\begin{cases}
2 \, d_{0j} + d_{0k}, & \text{if } i = 0, \\
2 \, d_{i0}, & \text{if } j = 0, \\
d_{ij} + d_{ik}, & \text{else,}
\end{cases}
\qquad \forall i, j, k \in V, \ i \neq j \neq k \neq i \qquad (21)
$$

the sum over all triples of the artist's route is the total distance of the artist and both stages.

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

## Summary
- **Objective (22):** the sum of the costs (21) of all three consecutive cities, i.e. the total
  distance of the artist and both stages.
- **Artist (4), (5), (15):** the artist enters and leaves every city exactly once, and the DFJ
  constraints (15) eliminate subtours. They are added in the callback, as in the DFJ model.
- **Linking constraints (23), (24):** if the artist travels $i \to j$, there is exactly one city $k$
  after $j$ and exactly one city $k$ before $i$. This gives $z_{ijk} = w_{ij} \cdot w_{jk}$.
