# S Model (One Variable for Both Stages)

The DFJ model, but the stages are no longer distinguished. The variables $u_{ij}$, $v_{ij}$ and
$x_i$ are replaced by a single variable $s_{ij}$.

## Sets and parameters
- $n$: number of concert cities (without the depot).
- $N = \lbrace 1, \dots, n \rbrace$: concert cities.
- $V = N \cup \lbrace 0 \rbrace$: all cities, where $0$ is the depot.
- $S$: subset of the cities $V$, used in the subtour elimination constraints.
- $d_{ij}$: distance from city $i$ to city $j$ in km, for $i, j \in V, \ i \neq j$.

## Variables
- $w_{ij} \in \lbrace 0, 1 \rbrace$: $1$, if the artist travels directly from city $i$ to city $j$,
  else $0$, for $i, j \in V, \ i \neq j$.
- $s_{ij} \in \lbrace 0, 1 \rbrace$: $1$, if one of the two stages travels directly from city $i$ to
  city $j$, else $0$, for $i, j \in V, \ i \neq j$.

## Model

$$
\begin{aligned}
\min \quad & \sum_{i \in V} \sum_{j \in V \setminus \lbrace i \rbrace} d_{ij} \left( w_{ij} + s_{ij} \right) & & (16) \\
\text{s.t.} \quad & \sum_{j \in N} w_{0j} = 1, \quad \sum_{j \in N} w_{j0} = 1 & & (4) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} w_{ij} = 1, \quad \sum_{j \in V \setminus \lbrace i \rbrace} w_{ji} = 1 & \forall i \in N \quad & (5) \\
& \sum_{i \in S} \sum_{j \in S \setminus \lbrace i \rbrace} w_{ij} \leq |S| - 1 & \forall S \subsetneq V, \ 2 \leq |S| \leq n \quad & (15) \\
& \sum_{j \in N} s_{0j} = 2, \quad \sum_{j \in N} s_{j0} = 2 & & (17) \\
& \sum_{j \in V \setminus \lbrace i \rbrace} s_{ij} = 1, \quad \sum_{j \in V \setminus \lbrace i \rbrace} s_{ji} = 1 & \forall i \in N \quad & (18) \\
& s_{ik} \geq w_{ij} + w_{jk} - 1 & \forall i, j, k \in N, \ i \neq j \neq k \neq i \quad & (19)
\end{aligned}
$$

## Summary
- **Objective (16):** the same as (1), since $s_{ij}$ counts the trips of both stages.
- **Depot (17):** both stages start and end at the depot, so two trips leave it and two trips enter
  it.
- **Every concert on one stage (18):** every concert city is entered and left exactly once by a
  stage.
- **Linking constraints (19):** if the artist travels $i \to j \to k$, a stage travels directly from
  $i$ to $k$, without deciding which one.

