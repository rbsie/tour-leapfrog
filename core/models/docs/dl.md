# DL Model (Desrochers and Laporte)

The MTZ model with the MTZ constraint for the artist lifted as proposed by Desrochers and Laporte.

## Sets and parameters
- $n$: number of concert cities (without the depot).
- $N = \lbrace 1, \dots, n \rbrace$: concert cities.
- $V = N \cup \lbrace 0 \rbrace$: all cities, where $0$ is the depot.
- $d_{ij}$: distance from city $i$ to city $j$ in km, for $i, j \in V, \ i \neq j$.

## Variables
- $w_{ij} \in \lbrace 0, 1 \rbrace$: $1$, if the artist travels directly from city $i$ to city $j$,
  else $0$, for $i, j \in V, \ i \neq j$.
- $u_{ij} \in \lbrace 0, 1 \rbrace$: $1$, if stage A travels directly from city $i$ to city $j$,
  else $0$, for $i, j \in V, \ i \neq j$.
- $v_{ij} \in \lbrace 0, 1 \rbrace$: $1$, if stage B travels directly from city $i$ to city $j$,
  else $0$, for $i, j \in V, \ i \neq j$.
- $x_i \in \lbrace 0, 1 \rbrace$: $1$, if the concert in city $i$ is played on stage A, $0$, if it
  is played on stage B, for $i \in N$.
- $y_i \in \lbrace 1, \dots, n \rbrace$: position of city $i$ in the artist's route, for $i \in N$.

## Model
The MTZ model with the constraint (6) replaced by the lifted constraint (6'):

$$
\begin{aligned}
\min \quad & \sum_{i \in V} \sum_{j \in V \setminus \lbrace i \rbrace} d_{ij} \left( u_{ij} + v_{ij} + w_{ij} \right) & & (1) \\
\text{s.t.} \quad & \sum_{j \in N} u_{0j} = 1, \quad \sum_{j \in N} u_{j0} = 1 & & (2) \\
& \sum_{j \in N} v_{0j} = 1, \quad \sum_{j \in N} v_{j0} = 1 & & (3) \\
& \sum_{j \in N} w_{0j} = 1, \quad \sum_{j \in N} w_{j0} = 1 & & (4) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} w_{ij} = 1, \quad \sum_{j \in V \setminus \lbrace i \rbrace} w_{ji} = 1 & \forall i \in N \quad & (5) \\
& y_i - y_j + n \, w_{ij} + (n-2) \, w_{ji} \leq n - 1 & \forall i, j \in N, \ i \neq j \quad & (6') \\
& \sum_{j \in V \setminus \lbrace i \rbrace} u_{ij} = x_i, \quad \sum_{j \in V \setminus \lbrace i \rbrace} u_{ji} = x_i & \forall i \in N \quad & (7) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} v_{ij} = 1 - x_i, \quad \sum_{j \in V \setminus \lbrace i \rbrace} v_{ji} = 1 - x_i & \forall i \in N \quad & (8) \\
& x_i + x_j \geq w_{ij} & \forall i, j \in N, \ i \neq j \quad & (9) \\
& x_i + x_j \leq 2 - w_{ij} & \forall i, j \in N, \ i \neq j \quad & (10) \\
& x_j \geq w_{0j} & \forall j \in N \quad & (11) \\
& y_i - y_j + (n+1) \, u_{ij} \leq n - 1 & \forall i, j \in N, \ i \neq j \quad & (12) \\
& y_i - y_j + (n+1) \, v_{ij} \leq n - 1 & \forall i, j \in N, \ i \neq j \quad & (13)
\end{aligned}
$$
