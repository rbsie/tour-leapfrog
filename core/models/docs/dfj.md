# DFJ Model (Dantzig-Fulkerson-Johnson)

Subtours of the artist are eliminated with DFJ constraints, and new linking constraints connect the
stages to the artist.

## Sets and parameters
- $n$: number of concert cities (without the depot).
- $N = \lbrace 1, \dots, n \rbrace$: concert cities.
- $V = N \cup \lbrace 0 \rbrace$: all cities, where $0$ is the depot.
- $S$: subset of the cities $V$, used in the subtour elimination constraints.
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

## Model

$$
\begin{aligned}
\min \quad & \sum_{i \in V} \sum_{j \in V \setminus \lbrace i \rbrace} d_{ij} \left( u_{ij} + v_{ij} + w_{ij} \right) & & (1) \\
\text{s.t.} \quad & \sum_{j \in N} u_{0j} = 1, \quad \sum_{j \in N} u_{j0} = 1 & & (2) \\
& \sum_{j \in N} v_{0j} = 1, \quad \sum_{j \in N} v_{j0} = 1 & & (3) \\
& \sum_{j \in N} w_{0j} = 1, \quad \sum_{j \in N} w_{j0} = 1 & & (4) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} w_{ij} = 1, \quad \sum_{j \in V \setminus \lbrace i \rbrace} w_{ji} = 1 & \forall i \in N \quad & (5) \\
& \sum_{i \in S} \sum_{j \in S \setminus \lbrace i \rbrace} w_{ij} \leq |S| - 1 & \forall S \subsetneq V, \ 2 \leq |S| \leq n \quad & (15) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} u_{ij} = x_i, \quad \sum_{j \in V \setminus \lbrace i \rbrace} u_{ji} = x_i & \forall i \in N \quad & (7) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} v_{ij} = 1 - x_i, \quad \sum_{j \in V \setminus \lbrace i \rbrace} v_{ji} = 1 - x_i & \forall i \in N \quad & (8) \\
& x_i + x_j \geq w_{ij} & \forall i, j \in N, \ i \neq j \quad & (9) \\
& x_i + x_j \leq 2 - w_{ij} & \forall i, j \in N, \ i \neq j \quad & (10) \\
& x_j \geq w_{0j} & \forall j \in N \quad & (11) \\
& u_{ik} + v_{ik} \geq w_{ij} + w_{jk} - 1 & \forall i, j, k \in N, \ i \neq j \neq k \neq i \quad & (14)
\end{aligned}
$$

## Summary
- **DFJ constraints (15):** subtour elimination constraint.
- **Lazy constraints:** there are $2^{n+1} - n - 3$ DFJ constraints, too many to add at once. Every
  integer solution is checked for subtours of the artist, and only the constraint (15) for the
  cities of a subtour is added. With the fractional subtour cuts, violated DFJ constraints are also
  separated at the LP solution of every node.
- **Linking constraints (14):** replace (12) and (13), since the positions $y_i$ no longer exist. If
  the artist travels $i \to j \to k$, a stage travels directly from $i$ to $k$; which stage follows
  from $x_i$ by (7) and (8). The trips from and to the depot follow from (2), (3), (7) and (8).

