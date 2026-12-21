import networkx as nx
from conftest import make_graph, to_nx_digraph

from orgalego.algorithms.kosaraju import feedback_loops, kosaraju


def _as_sets(components):
    return {frozenset(c) for c in components}


def test_kosaraju_matches_networkx(any_graph):
    expected = _as_sets(nx.strongly_connected_components(to_nx_digraph(any_graph)))
    components = kosaraju(any_graph)
    assert _as_sets(components) == expected
    assert sum(len(c) for c in components) == len(any_graph)


def test_feedback_loops_are_components_with_more_than_one_node(small_graph):
    assert _as_sets(feedback_loops(small_graph)) == {
        frozenset({"A", "B"}),
        frozenset({"C", "D", "E"}),
    }


def test_kosaraju_on_a_chain_has_no_loop():
    g = make_graph(
        [("A", 9), ("B", 5), ("C", 1)],
        [("A", "B", 1.0, True), ("B", "C", 1.0, True)],
    )
    assert _as_sets(kosaraju(g)) == {frozenset("A"), frozenset("B"), frozenset("C")}
    assert feedback_loops(g) == []
