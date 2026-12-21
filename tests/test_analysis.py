import networkx as nx
import pytest
from conftest import to_nx_merged_graph

from orgalego.algorithms.betweenness import betweenness_centrality
from orgalego.algorithms.bfs import bfs
from orgalego.algorithms.louvain_wrapper import detect_silos
from orgalego.analysis.diagnosis import (
    run_betweenness_diagnosis,
    run_bfs_diagnosis,
    run_diagnosis,
    run_dijkstra_diagnosis,
    run_kosaraju_diagnosis,
    run_kruskal_diagnosis,
    run_louvain_diagnosis,
)
from orgalego.analysis.finance import run_finance_report
from orgalego.analysis.sensitivity import run_sensitivity_analysis


def test_bfs_diagnosis_uses_the_undirected_view(master, capsys):
    distance, path = run_bfs_diagnosis(master, "85", "1", do_print=False)
    expected = bfs(master.as_undirected(), "85")
    assert distance == expected.distances["1"]
    assert path == expected.path_to("1")
    assert capsys.readouterr().out == ""


def test_diagnosis_wrappers_return_results_without_printing(master, capsys):
    path, cost = run_dijkstra_diagnosis(master, "85", "1", do_print=False)
    assert path[0] == "85" and path[-1] == "1" and cost > 0

    components = run_kosaraju_diagnosis(master, do_print=False)
    assert sum(len(c) for c in components) == len(master)

    mst, total = run_kruskal_diagnosis(master, do_print=False)
    assert total == mst.total_weight()

    scores = run_betweenness_diagnosis(master, do_print=False)
    assert set(scores) == set(master.node_ids())

    silos = run_louvain_diagnosis(master, do_print=False)
    assert silos["communities"]

    report = run_diagnosis(master, do_print=False)
    assert report.startswith("=" * 60)

    assert capsys.readouterr().out == ""


def test_betweenness_matches_networkx(small_graph):
    g = small_graph.as_undirected()
    expected = nx.betweenness_centrality(to_nx_merged_graph(g), weight="weight")
    assert betweenness_centrality(g) == {k: round(v, 4) for k, v in expected.items()}


def test_detect_silos_partitions_the_graph(master):
    result = detect_silos(master)
    members = [n for community in result["communities"] for n in community]
    assert sorted(members) == sorted(master.node_ids())
    assert 0 < result["modularity"] < 1


def test_finance_report_totals_add_up(master):
    report = run_finance_report(master, do_print=False)
    assert report["income"] + report["cost"] == pytest.approx(report["total"])
    assert report["income"] >= 0 >= report["cost"]


def test_sensitivity_analysis_leaves_master_unchanged(master):
    n_nodes, n_edges = len(master), len(master.edges)
    blocks = run_sensitivity_analysis(master, "73", "70", do_print=False)
    assert len(blocks) == 4
    assert (len(master), len(master.edges)) == (n_nodes, n_edges)
