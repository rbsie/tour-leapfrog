# MTZ Model (Miller-Tucker-Zemlin)

The artist and both stages have their own arc variables, and subtours are eliminated with MTZ
constraints on the positions of the cities in the artist's route.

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

$$
\begin{aligned}
\min \quad & \sum_{i \in V} \sum_{j \in V \setminus \lbrace i \rbrace} d_{ij} \left( u_{ij} + v_{ij} + w_{ij} \right) & & (1) \\
\text{s.t.} \quad & \sum_{j \in N} u_{0j} = 1, \quad \sum_{j \in N} u_{j0} = 1 & & (2) \\
& \sum_{j \in N} v_{0j} = 1, \quad \sum_{j \in N} v_{j0} = 1 & & (3) \\
& \sum_{j \in N} w_{0j} = 1, \quad \sum_{j \in N} w_{j0} = 1 & & (4) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} w_{ij} = 1, \quad \sum_{j \in V \setminus \lbrace i \rbrace} w_{ji} = 1 & \forall i \in N \quad & (5) \\
& y_i - y_j + n \, w_{ij} \leq n - 1 & \forall i, j \in N, \ i \neq j \quad & (6) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} u_{ij} = x_i, \quad \sum_{j \in V \setminus \lbrace i \rbrace} u_{ji} = x_i & \forall i \in N \quad & (7) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} v_{ij} = 1 - x_i, \quad \sum_{j \in V \setminus \lbrace i \rbrace} v_{ji} = 1 - x_i & \forall i \in N \quad & (8) \\
& x_i + x_j \geq w_{ij} & \forall i, j \in N, \ i \neq j \quad & (9) \\
& x_i + x_j \leq 2 - w_{ij} & \forall i, j \in N, \ i \neq j \quad & (10) \\
& x_j \geq w_{0j} & \forall j \in N \quad & (11) \\
& y_i - y_j + (n+1) \, u_{ij} \leq n - 1 & \forall i, j \in N, \ i \neq j \quad & (12) \\
& y_i - y_j + (n+1) \, v_{ij} \leq n - 1 & \forall i, j \in N, \ i \neq j \quad & (13)
\end{aligned}
$$

## Summary
- **Depot (2)-(4):** the artist and both stages leave the depot exactly once and return to it
  exactly once.
- **Artist (5), (6):** the artist enters and leaves every concert city exactly once. The MTZ
  constraint (6) eliminates subtours: if $w_{ij} = 1$, it becomes $y_j \geq y_i + 1$, so the
  positions increase along the route, which is impossible on a cycle without the depot.
- **Stages (7)-(10):** $x_i$ decides which stage plays in city $i$, and that stage enters and leaves
  the city exactly once. If the artist travels $i \to j$, (9) and (10) give $x_i + x_j = 1$, so two
  consecutive concerts are played on different stages.
- **Symmetry breaking (11):** The first concert is played on stage A, so a solution does not exist a
  second time with stages A and B swapped.
- **Order of the stages (12), (13):** without them, the stages could visit their cities in the wrong
  order or form subtours. A stage that travels $i \to j$ skips one concert, so $u_{ij} = 1$ gives
  $y_j \geq y_i + 2$ (MTZ with a step of two).
