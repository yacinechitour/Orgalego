"""Sensitivity analysis of the organizational diagnosis.

We perturb the graph (add or remove an edge, change a weight, remove a node)
and compare a set of metrics before and after. This shows which relations or
entities are structurally important.

Compared metrics:
    - BFS distance between two given poles;
    - Dijkstra cost between those poles;
    - maximum centrality (intensity of the main bottleneck);
    - total cost of the minimal skeleton (Kruskal);
    - number of non-trivial strongly connected components (Kosaraju).
"""

import copy
import math

from orgalego.algorithms.betweenness import betweenness_centrality
from orgalego.algorithms.bfs import hierarchical_distance
from orgalego.algorithms.dijkstra import shortest_path
from orgalego.algorithms.kosaraju import feedback_loops
from orgalego.algorithms.kruskal import kruskal
from orgalego.core.modeling.edge import Edge
from orgalego.core.modeling.graph import OrgGraph

# ----------------------------------------------------------------------
# Perturbation scenarios (each returns a new modified graph)
# ----------------------------------------------------------------------


def add_edge_scenario(graph: OrgGraph, edge: Edge) -> OrgGraph:
    """Return a copy of the graph with one edge added."""
    g = copy.deepcopy(graph)
    g.add_edge(edge)
    return g


def remove_edge_scenario(graph: OrgGraph, source: str, target: str) -> OrgGraph:
    """Return a copy of the graph without the (source, target) edge."""
    g = OrgGraph()
    for node in graph.nodes.values():
        g.add_node(node)
    key = {source, target}
    for e in graph.edges:
        if {e.source, e.target} == key:
            continue
        g.add_edge(e)
    return g


def change_weight_scenario(
    graph: OrgGraph, source: str, target: str, new_weight: float
) -> OrgGraph:
    """Return a copy of the graph with the (source, target) weight changed."""
    g = OrgGraph()
    for node in graph.nodes.values():
        g.add_node(node)
    key = {source, target}
    for e in graph.edges:
        if {e.source, e.target} == key:
            g.add_edge(Edge(e.source, e.target, new_weight, e.directed))
        else:
            g.add_edge(e)
    return g


def remove_node_scenario(graph: OrgGraph, node_id: str) -> OrgGraph:
    """Return a copy of the graph without node_id and its edges."""
    g = OrgGraph()
    for node in graph.nodes.values():
        if node.id != node_id:
            g.add_node(node)
    for e in graph.edges:
        if e.source != node_id and e.target != node_id:
            g.add_edge(e)
    return g


# ----------------------------------------------------------------------
# Metric computation
# ----------------------------------------------------------------------


def compute_metrics(graph: OrgGraph, pole_a: str, pole_b: str) -> dict:
    """Compute the reference set of metrics on a graph.

    Communication distances (BFS hops and Dijkstra cost) are measured on an
    UNDIRECTED view of the graph: a communication channel is symmetric, so the
    formal (directed) authority must not turn a reachable pair into
    'unreachable'. Centrality, MST and feedback loops keep using the graph as
    given (the loop count, in particular, depends on the real orientation).
    """
    comm_graph = graph.as_undirected()
    both = pole_a in graph.nodes and pole_b in graph.nodes
    bfs_dist = hierarchical_distance(comm_graph, pole_a, pole_b) if both else None
    _, dij_cost = (
        shortest_path(comm_graph, pole_a, pole_b) if both else (None, math.inf)
    )
    scores = betweenness_centrality(graph)
    max_centrality = max(scores.values()) if scores else 0.0
    mst = kruskal(graph)
    mst_weight = mst.total_weight()
    n_loops = len(feedback_loops(graph))

    return {
        "bfs_distance": bfs_dist,
        "dijkstra_cost": None if dij_cost == math.inf else round(dij_cost, 2),
        "max_centrality": round(max_centrality, 4),
        "mst_weight": mst_weight,
        "n_feedback_loops": n_loops,
    }


def _fmt(value) -> str:
    return "unreachable" if value is None else str(value)


# ===========================================================================
# High-level wrapper (notebook-facing API)
# ===========================================================================


def _delta(before, after):
    """Signed numeric delta between two metric values (None-safe).

    Returns (delta, became_unreachable, became_reachable, changed).
    """
    if before is None and after is None:
        return 0.0, False, False, False
    if before is not None and after is None:
        return None, True, False, True  # connection lost
    if before is None and after is not None:
        return None, False, True, True  # connection gained
    d = round(after - before, 3)
    return d, False, False, (d != 0)


def _impact_score(before: dict, after: dict) -> float:
    """A single 0..n magnitude of how much the diagnosis moved.

    Sum of normalized absolute relative changes over the comparable metrics,
    plus a strong penalty when a pair becomes unreachable (a qualitative
    break, not just a numeric shift). Used only to RANK scenarios by impact.
    """
    score = 0.0
    for key in (
        "bfs_distance",
        "dijkstra_cost",
        "max_centrality",
        "mst_weight",
        "n_feedback_loops",
    ):
        b, a = before[key], after[key]
        if b is None or a is None:
            if b != a:
                score += 1.0  # reachability flip: big qualitative impact
            continue
        denom = abs(b) if b not in (0, 0.0) else 1.0
        score += abs(a - b) / denom
    return round(score, 3)


def _scenario_block(
    graph: OrgGraph, title: str, perturbed: OrgGraph, source, target, note: str
) -> dict:
    """Compute the full before/after metric set for one scenario."""
    before = compute_metrics(graph, source, target)
    after = compute_metrics(perturbed, source, target)
    impact = _impact_score(before, after)
    return {
        "scenario": title,
        "before": before,
        "after": after,
        "impact": impact,
        "note": note,
    }


def run_sensitivity_analysis(
    graph: OrgGraph, source, target, do_print: bool = True
) -> list[dict]:
    """Rich sensitivity analysis: perturb the graph and measure how much the
    diagnosis moves.

    For EACH scenario we recompute the full diagnostic metric set
    (BFS distance, Dijkstra cost, max betweenness, Kruskal skeleton cost,
    number of strongly connected loops) and report the before/after and the
    signed delta. Scenarios are then ranked by an aggregate impact score, and
    a robustness verdict is given for the source->target pair.

    Scenarios:
        1. add a direct link source -> target (shortcut);
        2. remove the most central node (excluding source/target);
        3. increase the weight of the first edge on the shortest path;
        4. cut a key coordination edge on the path (remove it entirely).

    Everything runs on copies; the master graph is never modified.
    Returns the list of scenario result dicts.
    """
    from orgalego.algorithms.betweenness import betweenness_centrality
    from orgalego.algorithms.dijkstra import shortest_path

    blocks: list[dict] = []
    base = compute_metrics(graph, source, target)

    # --- Scenario 1: add a direct shortcut ---
    g1 = add_edge_scenario(graph, Edge(source, target, weight=0.5, directed=False))
    blocks.append(
        _scenario_block(
            graph,
            "1. add direct shortcut",
            g1,
            source,
            target,
            "a direct channel should shorten the path and lower its cost",
        )
    )

    # --- Scenario 2: remove the most central node (not source/target) ---
    scores = betweenness_centrality(graph.as_undirected())
    central = next(
        nid
        for nid, _ in sorted(scores.items(), key=lambda kv: -kv[1])
        if nid not in (source, target)
    )
    g2 = remove_node_scenario(graph, central)
    blocks.append(
        _scenario_block(
            graph,
            "2. remove central node",
            g2,
            source,
            target,
            f"removing {graph.nodes[central].label} (top relay) tests robustness",
        )
    )

    # --- Scenario 3: increase the weight of the first edge on the path ---
    path, _ = shortest_path(graph.as_undirected(), source, target)
    if path and len(path) >= 2:
        u, v = path[0], path[1]
        g3 = change_weight_scenario(graph, u, v, new_weight=10.0)
        note3 = (
            f"more friction on {graph.nodes[u].label}--"
            f"{graph.nodes[v].label} raises the cost"
        )
    else:
        g3, note3 = graph, "no path to perturb"
    blocks.append(
        _scenario_block(graph, "3. heavier path edge", g3, source, target, note3)
    )

    # --- Scenario 4: cut a key coordination edge on the path ---
    if path and len(path) >= 3:
        # cut the middle hop (a relay link), the most disruptive removal
        mid = len(path) // 2
        cu, cv = path[mid - 1], path[mid]
        g4 = remove_edge_scenario(graph, cu, cv)
        note4 = (
            f"cutting {graph.nodes[cu].label}--{graph.nodes[cv].label} "
            f"forces a detour or breaks the link"
        )
    else:
        g4, note4 = graph, "path too short to cut a relay"
    blocks.append(
        _scenario_block(graph, "4. cut coordination edge", g4, source, target, note4)
    )

    if do_print:
        _print_sensitivity_report(graph, source, target, base, blocks)
    return blocks


_METRIC_LABELS = {
    "bfs_distance": "BFS distance",
    "dijkstra_cost": "Dijkstra cost",
    "max_centrality": "Max betweenness",
    "mst_weight": "Skeleton cost",
    "n_feedback_loops": "SCC loops",
}


def _print_sensitivity_report(graph, source, target, base, blocks) -> None:
    """Readable, jury-friendly report: per-scenario metric deltas, an impact
    ranking, and a robustness verdict."""
    print(
        f"SENSITIVITY ANALYSIS  |  pair {source} ({graph.nodes[source].label})"
        f"  ->  {target} ({graph.nodes[target].label})"
    )
    print("=" * 78)
    print("Baseline metrics (unperturbed graph):")
    for k, lab in _METRIC_LABELS.items():
        print(f"    {lab:18} {_fmt(base[k])}")
    print()

    # Per-scenario detail.
    for blk in blocks:
        print(f"[{blk['scenario']}]  - {blk['note']}")
        print(f"    impact score: {blk['impact']}")
        print(f"    {'metric':18} {'before':>10} {'after':>10}   change")
        for k, lab in _METRIC_LABELS.items():
            b, a = blk["before"][k], blk["after"][k]
            d, lost, gained, changed = _delta(b, a)
            if lost:
                tag = "  CONNECTION LOST"
            elif gained:
                tag = "  CONNECTION GAINED"
            elif changed:
                tag = f"  ({'+' if (d or 0) > 0 else ''}{d})"
            else:
                tag = "  ="
            print(f"    {lab:18} {_fmt(b):>10} {_fmt(a):>10}{tag}")
        print()

    # Impact ranking.
    ranked = sorted(blocks, key=lambda b: -b["impact"])
    print("Impact ranking (largest diagnostic shift first):")
    for i, blk in enumerate(ranked, 1):
        print(f"    {i}. {blk['scenario']:26} impact={blk['impact']}")
    print()

    # Robustness verdict for the pair.
    worst = ranked[0]
    lost_pairs = [
        b
        for b in blocks
        if b["before"]["bfs_distance"] is not None
        and b["after"]["bfs_distance"] is None
    ]
    print("Verdict:")
    if lost_pairs:
        names = ", ".join(b["scenario"] for b in lost_pairs)
        print(
            f"    FRAGILE link: the {source}->{target} connection BREAKS under "
            f"[{names}]. The path depends on a single critical relay."
        )
    else:
        print(
            f"    ROBUST link: the {source}->{target} connection survives every "
            f"perturbation; the most disruptive is '{worst['scenario']}' "
            f"(impact {worst['impact']}), but communication still flows."
        )
    print(
        "    Reading: a metric that moves a lot, or a connection that breaks, "
        "marks a structurally important relation or relay."
    )
