import networkx as nx
import pytest
from conftest import to_nx_merged_graph

from orgalego.algorithms.kruskal import UnionFind, kruskal


def test_kruskal_weight_matches_networkx(any_graph):
    reference = to_nx_merged_graph(any_graph)
    tree = nx.minimum_spanning_tree(reference, weight="weight")
    # kruskal() rounds each kept weight to 2 decimals.
    expected = sum(round(w, 2) for _, _, w in tree.edges(data="weight"))
    mst = kruskal(any_graph)
    assert mst.total_weight() == pytest.approx(expected)
    assert all(reference.has_edge(e.source, e.target) for e in mst.edges)


def test_kruskal_is_spanning_forest(any_graph):
    reference = to_nx_merged_graph(any_graph)
    mst = kruskal(any_graph)
    assert set(mst.node_ids()) == set(any_graph.node_ids())
    assert len(mst.edges) == len(any_graph) - nx.number_connected_components(reference)
    forest = nx.Graph([(e.source, e.target) for e in mst.edges])
    assert nx.is_forest(forest)


def test_kruskal_small_graph(small_graph):
    mst = kruskal(small_graph)
    kept = {frozenset((e.source, e.target)) for e in mst.edges}
    assert kept == {
        frozenset("BC"),
        frozenset("DE"),
        frozenset("AF"),
        frozenset("CD"),
        frozenset("AB"),
    }
    assert mst.total_weight() == 10.0


def test_union_find_union_and_find():
    uf = UnionFind(["a", "b", "c", "d"])
    assert uf.union("a", "b") is True
    assert uf.union("c", "d") is True
    assert uf.find("a") == uf.find("b")
    assert uf.find("a") != uf.find("c")
    assert uf.union("b", "a") is False
    assert uf.union("b", "d") is True
    assert len({uf.find(x) for x in "abcd"}) == 1
