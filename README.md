# OrgaLego

[![CI](https://github.com/yacinechitour/Orgalego/actions/workflows/ci.yml/badge.svg)](https://github.com/yacinechitour/Orgalego/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

OrgaLego models an organization as a weighted directed graph and answers
management questions with graph algorithms: how far someone is from the top,
which communication path costs least, where dependency loops and bottlenecks
are, and which groups mostly work among themselves.

Student project by Yacine Chitour and Rayane El-Fatimi, International Bachelor
of Science in Artificial Intelligence (IBSAI / PSAI), Université PSL, June 2026.

## Model

- Nodes are the entities of the organization: the organization itself,
  divisions, teams, support units and people. Each node has a `rank` between
  0 and 10, split into three bands: base `[0, 4)`, intermediate `[4, 7)` and
  top `[7, 10]`.
- Edges carry work from a source to a target, and the weight is the intensity
  or cost of the relation. A relation that goes both ways is stored as two
  directed edges, which can have different weights.
- A node's workload is computed at load time as the sum of the weights of the
  edges it receives. It is not stored in the data.

The whole organization is described in one JSON file (`data/org_master.json`).
The code only uses generic node types and roles (organization, division, team,
person; lead, contributor, member...), so another organization can be
described with another data file.

## Algorithms

BFS, Dijkstra, Kosaraju and Kruskal (with union-find) are written by hand in
plain Python. Betweenness centrality and Louvain community detection use
NetworkX.

| Question | Algorithm | File | Implementation |
| --- | --- | --- | --- |
| How many levels separate two entities? | BFS | `algorithms/bfs.py` | by hand |
| Which communication path costs least? | Dijkstra | `algorithms/dijkstra.py` | by hand |
| Where do entities depend on each other in a loop? | Kosaraju (strongly connected components) | `algorithms/kosaraju.py` | by hand |
| Which relations keep everyone connected at the lowest cost? | Kruskal (minimum spanning tree) | `algorithms/kruskal.py` | by hand |
| Who sits on most of the shortest paths? | Betweenness centrality | `algorithms/betweenness.py` | NetworkX |
| Which groups mostly work among themselves? | Louvain | `algorithms/louvain_wrapper.py` | NetworkX |

The `analysis/` package builds on these modules.

`diagnosis.py` has one `run_*_diagnosis` function per algorithm. Each prints
a short report and returns the raw result; with `do_print=False` it only
returns it. Kosaraju runs on the directed graph. The other diagnoses use an
undirected view, since a communication channel works both ways.

`sensitivity.py` changes the graph in four ways (adds a shortcut, removes the
most central node, makes an edge on the path heavier, cuts an edge on the
path) and compares the metrics before and after each change.

`finance.py` computes the net financial flow per unit and per team, and
compares each person's flow with their workload.

## Dataset

`data/org_master.json` is a fictional model of Université PSL with 623 nodes
and 1,512 directed edges. It has 1 organization, 8 schools (ENS, MINES Paris,
Dauphine, ESPCI and others), 35 teams or labs, 19 support units
(administration, housing, sports, student union and others) and 560 people,
65 of whom hold more than one role. `tests/test_dataset.py` checks these
figures.

## Installation

With [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/yacinechitour/Orgalego.git
cd Orgalego
uv sync
```

Or with pip, in a virtual environment:

```bash
pip install -e .
```

The only runtime dependency is NetworkX.

## Usage

From the repository root:

```python
from orgalego.analysis.diagnosis import run_bfs_diagnosis, run_dijkstra_diagnosis
from orgalego.core.loader import load_graph

graph = load_graph("data/org_master.json")
print(len(graph), "nodes,", len(graph.edges), "edges")

run_bfs_diagnosis(graph, source="85", target="1")
run_dijkstra_diagnosis(graph, source="85", target="1")
```

Output:

```text
623 nodes, 1512 edges
BFS  | source=85  target=1
  85 (Hana Eustache)  ->  1 (PSL University)
  Distance: 4 hop(s)
  Path: Hana Eustache -> Clara Martins -> MSc Artificial Intelligence (PSAI) -> Paris School of AI -> PSL University
  Interpretation: PSL University is 4 relation(s) away from Hana Eustache.
Dijkstra  | source=85  target=1
  Total cost: 5.5
  Path:
    85 -> Hana Eustache (representative)
    70 -> Clara Martins (lead)
    69 -> MSc Artificial Intelligence (PSAI) ()
    34 -> Paris School of AI ()
    1 -> PSL University ()
  Interpretation: communication must go through Clara Martins, MSc Artificial Intelligence (PSAI), Paris School of AI.
```

The notebook `demo.ipynb` runs every analysis on the PSL dataset:

```bash
uv run --with jupyterlab jupyter lab demo.ipynb
```

## Tests

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

The tests compare BFS, Dijkstra, Kosaraju and Kruskal with NetworkX on a small
hand-built graph and on the PSL dataset. GitHub Actions runs them on Python
3.10 to 3.13.

## Repository structure

```text
.
├── data/
│   └── org_master.json        # PSL dataset
├── demo.ipynb                 # analyses on the PSL dataset
├── orgalego/
│   ├── core/
│   │   ├── loader.py          # JSON -> OrgGraph
│   │   └── modeling/          # node.py, edge.py, graph.py
│   ├── algorithms/            # bfs, dijkstra, kosaraju, kruskal, betweenness, louvain_wrapper
│   └── analysis/              # diagnosis, sensitivity, finance
├── tests/
└── pyproject.toml
```

## License

MIT, see [LICENSE](LICENSE).
