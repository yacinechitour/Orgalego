import itertools
import math

import networkx as nx
import pytest
from conftest import make_graph, to_nx_digraph

from orgalego.algorithms.dijkstra import dijkstra, shortest_path


def _sources(graph):
    ids = graph.node_ids()
    return ids[:: max(1, len(ids) // 8)]


def test_dijkstra_distances_match_networkx(any_graph):
    reference = to_nx_digraph(any_graph)
    for s in _sources(any_graph):
        expected = nx.single_source_dijkstra_path_length(reference, s, weight="weight")
        result = dijkstra(any_graph, s)
        for nid in any_graph.node_ids():
            if nid in expected:
                assert result.distances[nid] == pytest.approx(expected[nid])
            else:
                assert result.distances[nid] == math.inf


def test_dijkstra_path_cost_equals_distance(any_graph):
    reference = to_nx_digraph(any_graph)
    for s in _sources(any_graph):
        result = dijkstra(any_graph, s)
        for target, dist in result.distances.items():
            path = result.path_to(target)
            if path is None:
                continue
            cost = sum(reference[u][v]["weight"] for u, v in itertools.pairwise(path))
            assert path[0] == s and path[-1] == target
            assert cost == pytest.approx(dist)


def test_dijkstra_uses_cheapest_parallel_edge():
    g = make_graph([("X", 5), ("Y", 5)], [("X", "Y", 5.0, True), ("X", "Y", 2.5, True)])
    assert shortest_path(g, "X", "Y") == (["X", "Y"], 2.5)


def test_dijkstra_unreachable_returns_none(small_graph):
    path, cost = shortest_path(small_graph, "A", "G")
    assert path is None
    assert cost == math.inf
    assert shortest_path(small_graph, "A", "D") == (["A", "B", "C", "D"], 4.0)
    with pytest.raises(ValueError):
        dijkstra(small_graph, "missing")
