# Optimization of Concert Tours with Two Alternating Stages

## About
Large concert tours often travel with two identical stage sets, so that one stage can already be
assembled in the next city while the other is still in use. The two stages alternate, each one
leapfrogging over the other along the route.

This repo models this problem mathematically and finds a tour order that minimizes the total
distance travelled by the artist and both stages.


## Problem Description
Given a set of cities and their pairwise distances, find an order of the cities such that

- the artist visits every city exactly once,
- the concert in each city is played on exactly one of the two stages (A or B),
- the stages alternate: one stage plays all concerts at odd positions, the other all concerts at
  even positions,
- if the tour has a depot, the artist and both stages start and end there.

The objective is to minimize the total distance travelled by the artist and both stages. This can be
seen as an extension of the Travelling Salesman Problem (TSP).

The mixed-integer program (MIP) formulations of the problem can be found in ``/core/models/docs``.


**Tour with a depot:** the artist and both stages start and end at the depot.

```
                              stage A
  ┌───────┐┌────────────┐┌────────────┐ ┌──────┐  ┌───────────────┐
  │       ▼│            ▼│            ▼ │      ▼  │               ▼
depot ──► c1 ──► c2 ──► c3 ──► c4 ──► ··· ──► c(n-1) ──► cn ──► depot
   │             ▲│            ▲│     ▲ │                ▲│        ▲
   └─────────────┘└────────────┘└─────┘ └────────────────┘└────────┘
                              stage B

artist:  depot → c1 → c2 → c3 → ... → cn → depot
stage A: depot → c1 → c3 → ... → c(n-1) → depot
stage B: depot → c2 → c4 → ... → cn → depot
```

**Open tour (without a depot):** the artist and both stages start at their first concert and end at
their last one.

```
                    stage A
 ┌────────────┐┌────────────┐ ┌──────┐
 │            ▼│            ▼ │      ▼
c1 ──► c2 ──► c3 ──► c4 ──► ··· ──► c(n-1) ──► cn
        │            ▲│     ▲ │                ▲
        └────────────┘└─────┘ └────────────────┘
                    stage B

artist:  c1 → c2 → c3 → ... → cn
stage A: c1 → c3 → ... → c(n-1)
stage B: c2 → c4 → ... → cn
```

## Project Structure
- `core/`: 
  - `data.py`: loads the city datasets and calculates the distances
  - `solver.py`: solves the model and reconstructs the routes of the artist and both stages
  - `heuristic.py`: start heuristic (nearest neighbour) for a MIP start and improvement heuristic
    (2-opt) in the Gurobi callback
  - `models/`: implementation of the MIP models
- `scripts/`:
  - `compare_models.py`: script to run the models; logs and saves the results
- `datasets/`: the city datasets

## Getting started

### Installation
```bash
# Clone the repository and open the project
git clone https://github.com/rbsie/tour-leapfrog.git
cd tour-leapfrog

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Comparing the models
To compare the available models, run
```bash
python scripts/compare_models.py
```
The default settings are currently set to:
- `DATASET = 'eras_cities_all.csv'`: dataset
- `NUM_CITIES = [15, 20]`: instance sizes; the first `NUM_CITIES` of the `DATASET` are used
- `OPEN_TOUR = False`: if False, the depot approach is used with the first city of `DATASET` as the depot;
 if True, a open tour with dummy depot is used
- `TIMELIMIT=60*60` seconds
- `MIP_GAP = None`: mip gap at which Gurobi stops
- `MIP_START = True`: if True, the nearest neighbour heuristic is used as the initial solution
- `IMPROVE_HEURISTIC = True`: if True, the 2-opt heuristic is applied to every new solution found
- `MODELS_PER_CUTS= {'None': [], 'integer': ['QTSP'], 'fractional': ['QTSP', 'QTSP+']}`: models solved with each setting of the subtour cuts

### Own datasets
To use your own datasets, use a CSV file with one row per city with the columns `city`, `country`,
`lat` and `lon` (in degrees), and at least 3 cities (at least 5 for the QTSP+ model). The first city is the default depot.

## Notes
- The model grows quickly with the number of cities, so solving to optimality may take very long for
  larger instances! Set a time limit or a MIP gap to stop the solver earlier and view the best
  solution found so far.
- The models are solved with Gurobi, which needs a licence (https://www.gurobi.com/); without one,
  it only solves small instances.
- The problem is of course only a simplified model of real world concert tours, so additional
  constraints such as venue availability are not considered.


## Background
Large concert tours require a lot of logistics. Taylor Swift's *Eras Tour*, for example, comprised
149 shows in 51 cities across five continents [1], and its production was transported by roughly 90
semitrucks [2]. Moving such a production from one venue to the next is a logistical challenge:
building and dismantling the stage alone can take days, which is often longer than the gap between
two shows [3].

Traveling with two identical stage sets is documented, for example, for Ed Sheeran's 2018 stadium
tour [3]. For other productions this is rarely made public; for the Eras Tour, the use of two
alternating stages is assumed mainly from fan discussions [4]. Out of my personal interest in live
music, I want to investigate how this problem can be modelled mathematically and how the order of a
tour can be optimized for it.

## References
1. Wikipedia. [The Eras Tour](https://en.wikipedia.org/wiki/The_Eras_Tour). 2026.
2. Wikipedia. [Concert Tour](https://en.wikipedia.org/wiki/Concert_tour). 2026. 
3. Averitt Express.
   [Ed Sheeran: The Logistics Behind 2018's Biggest Tour](https://www.averitt.com/blog/ed-sheeran-logistics-behind-2018s-biggest-tour). 2019.
4. r/TaylorSwift.
   [I Just Learned She Used Two Stages](https://www.reddit.com/r/TaylorSwift/comments/1641jud/i_just_learned_she_used_2_stages/). 2023.
