import pytest
from conftest import make_graph

from orgalego.core.loader import build_graph
from orgalego.core.modeling.edge import Edge
from orgalego.core.modeling.node import Node, rank_band


@pytest.mark.parametrize("rank", [-0.1, 10.1])
def test_node_rejects_rank_out_of_range(rank):
    with pytest.raises(ValueError):
        Node(id="x", label="x", rank=rank)


@pytest.mark.parametrize(
    ("rank", "band"),
    [
        (0, "base"),
        (3.9, "base"),
        (4, "intermediate"),
        (6.9, "intermediate"),
        (7, "top"),
        (10, "top"),
    ],
)
def test_rank_band(rank, band):
    assert rank_band(rank) == band
    assert Node(id="x", label="x", rank=rank).band == band


def test_edge_rejects_self_loop_and_negative_weight():
    with pytest.raises(ValueError):
        Edge("a", "a")
    with pytest.raises(ValueError):
        Edge("a", "b", weight=-1)


def test_add_edge_rejects_unknown_endpoint():
    g = make_graph([("A", 5)], [])
    with pytest.raises(ValueError):
        g.add_edge(Edge("A", "Z"))
    with pytest.raises(ValueError):
        g.add_edge("Z", "A")


def test_remove_node_drops_its_edges():
    g = make_graph(
        [("A", 9), ("B", 5), ("C", 1)],
        [("A", "B", 2.0, True), ("C", "B", 3.0, True), ("A", "C", 1.0, False)],
    )
    g.remove_node("B")
    assert g.node_ids() == ["A", "C"]
    assert [(e.source, e.target) for e in g.edges] == [("A", "C")]
    assert g.neighbors("A") == [("C", 1.0)]
    assert g.neighbors("C") == [("A", 1.0)]


def test_workload_is_the_work_received():
    data = {
        "nodes": [{"id": i, "rank": 5} for i in (1, 2, 3)],
        "edges": [
            {"source": 1, "target": 2, "weight": 2, "directed": True},
            {"source": 3, "target": 2, "weight": 3, "directed": True},
            {"source": 1, "target": 3, "weight": 1, "directed": False},
        ],
    }
    g = build_graph(data)
    assert g.nodes["2"].workload == 5
    assert g.nodes["3"].workload == 1
    assert g.nodes["1"].workload == 1
