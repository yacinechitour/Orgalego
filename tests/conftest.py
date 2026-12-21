from pathlib import Path

import networkx as nx
import pytest

from orgalego.core.loader import load_graph
from orgalego.core.modeling.edge import Edge
from orgalego.core.modeling.graph import OrgGraph
from orgalego.core.modeling.node import Node

DATA = Path(__file__).resolve().parent.parent / "data" / "org_master.json"


def make_graph(nodes, edges) -> OrgGraph:
    """nodes: [(id, rank)], edges: [(source, target, weight, directed)]."""
    g = OrgGraph()
    for nid, rank in nodes:
        g.add_node(Node(id=nid, label=nid, rank=rank))
    for u, v, w, directed in edges:
        g.add_edge(Edge(u, v, w, directed))
    return g


def to_nx_digraph(graph: OrgGraph) -> nx.DiGraph:
    """Reference graph for BFS / Dijkstra / Kosaraju.

    Built from the edge list, not from the adjacency used by the code under
    test: a directed edge gives one arc, an undirected edge gives two. When
    several arcs join the same pair, the cheapest one is kept.
    """
    g = nx.DiGraph()
    g.add_nodes_from(graph.node_ids())
    for e in graph.edges:
        arcs = [(e.source, e.target)]
        if not e.directed:
            arcs.append((e.target, e.source))
        for u, v in arcs:
            if g.has_edge(u, v):
                g[u][v]["weight"] = min(g[u][v]["weight"], e.weight)
            else:
                g.add_edge(u, v, weight=e.weight)
    return g


def to_nx_merged_graph(graph: OrgGraph) -> nx.Graph:
    """Reference graph for Kruskal: one undirected edge per pair, with the
    weights of all edges between the two nodes summed."""
    g = nx.Graph()
    g.add_nodes_from(graph.node_ids())
    for e in graph.edges:
        if g.has_edge(e.source, e.target):
            g[e.source][e.target]["weight"] += e.weight
        else:
            g.add_edge(e.source, e.target, weight=e.weight)
    return g


@pytest.fixture(scope="session")
def master() -> OrgGraph:
    return load_graph(str(DATA))


@pytest.fixture
def small_graph() -> OrgGraph:
    """Mixed directed / undirected edges, an anti-parallel pair (A, B), two
    parallel arcs A -> C, a cycle C, D, E, a node F that nothing reaches and
    an isolated node G."""
    return make_graph(
        [("A", 9), ("B", 6), ("C", 5), ("D", 3), ("E", 2), ("F", 1), ("G", 0)],
        [
            ("A", "B", 1.0, True),
            ("B", "A", 4.0, True),
            ("A", "C", 5.0, True),
            ("A", "C", 2.5, True),
            ("B", "C", 1.0, True),
            ("B", "D", 7.0, True),
            ("C", "D", 2.0, False),
            ("D", "E", 1.0, True),
            ("E", "C", 3.0, True),
            ("F", "A", 1.0, True),
        ],
    )


@pytest.fixture(params=["small", "small_undirected", "master", "master_undirected"])
def any_graph(request, small_graph, master) -> OrgGraph:
    graphs = {
        "small": lambda: small_graph,
        "small_undirected": small_graph.as_undirected,
        "master": lambda: master,
        "master_undirected": master.as_undirected,
    }
    return graphs[request.param]()
