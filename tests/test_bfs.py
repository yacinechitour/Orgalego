import itertools

import networkx as nx
import pytest
from conftest import to_nx_digraph

from orgalego.algorithms.bfs import bfs, hierarchical_distance


def _sources(graph):
    ids = graph.node_ids()
    return ids[:: max(1, len(ids) // 8)]


def test_bfs_distances_match_networkx(any_graph):
    reference = to_nx_digraph(any_graph)
    for s in _sources(any_graph):
        expected = nx.single_source_shortest_path_length(reference, s)
        assert bfs(any_graph, s).distances == expected


def test_bfs_path_is_valid(any_graph):
    reference = to_nx_digraph(any_graph)
    for s in _sources(any_graph):
        result = bfs(any_graph, s)
        for target, dist in result.distances.items():
            path = result.path_to(target)
            assert path[0] == s and path[-1] == target
            assert len(path) == dist + 1
            assert all(reference.has_edge(u, v) for u, v in itertools.pairwise(path))


def test_bfs_unreachable_and_unknown_source(small_graph):
    result = bfs(small_graph, "A")
    assert result.path_to("F") is None
    assert result.path_to("G") is None
    assert hierarchical_distance(small_graph, "A", "G") is None
    assert hierarchical_distance(small_graph, "A", "E") == 3
    with pytest.raises(ValueError):
        bfs(small_graph, "missing")
