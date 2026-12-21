"""Organizational diagnosis engine.

Runs the hand-coded algorithms on a graph and produces a structured text
report, with simple and transparent interpretations (real rules, no AI).

The diagnosis covers:
    1. BFS         : hierarchical distance from an entity to top management;
    2. Dijkstra    : least costly communication path between two poles;
    3. Kosaraju    : dependency loops (strongly connected components);
    4. Kruskal     : minimal coordination skeleton;
    5. Betweenness : bottlenecks.
"""

from orgalego.algorithms.betweenness import betweenness_centrality
from orgalego.algorithms.bfs import bfs
from orgalego.algorithms.dijkstra import shortest_path
from orgalego.algorithms.kosaraju import feedback_loops
from orgalego.algorithms.kruskal import kruskal
from orgalego.core.modeling.graph import OrgGraph


def _label(graph: OrgGraph, node_id: str) -> str:
    """Display label of a node (or its id as a fallback)."""
    node = graph.nodes.get(node_id)
    return node.label if node else node_id


def _first_with_role(graph: OrgGraph, role_family: str) -> str | None:
    """Id of the first node whose role_family matches (or None)."""
    for nid, node in graph.nodes.items():
        if node.role_family == role_family:
            return nid
    return None


def _first_with_type(graph: OrgGraph, node_type: str):
    """Id of the first node of a given node_type (or None)."""
    for nid, node in graph.nodes.items():
        if node.node_type == node_type:
            return nid
    return None


def _auto_endpoints(graph: OrgGraph) -> dict:
    """Pick meaningful BFS / Dijkstra endpoints on the master graph.

    Endpoints are found by role/type (works with numeric ids):
        root        : top of the institutional chain (an institution node);
        deep_node   : a contributor (deepest level);
        flow_source : a contributor;
        flow_target : a lead.
    """
    # Highest institution = the one with the largest z among institutions.
    institutions = [n for n in graph.nodes.values() if n.node_type == "organization"]
    if institutions:
        root = max(institutions, key=lambda n: n.rank).id
    else:
        root = _first_with_type(graph, "team") or next(iter(graph.nodes), None)

    contributor = _first_with_role(graph, "contributor")
    lead = _first_with_role(graph, "lead")

    return {
        "root": root,
        "deep_node": contributor or root,
        "flow_source": contributor or root,
        "flow_target": lead or root,
    }


def run_diagnosis(
    graph: OrgGraph,
    root: str | None = None,
    deep_node: str | None = None,
    flow_source: str | None = None,
    flow_target: str | None = None,
    bottleneck_threshold: float = 0.15,
    do_print: bool = True,
) -> str:
    """Build the complete diagnosis report, print it, and return it as text.

    On the master graph, the endpoints can be left as None: meaningful
    ones (a contributor, a lead, the organization root) are detected
    automatically. The
    algorithms always run on the graph passed in, which must be the MASTER
    (people) graph, never the aggregated roles view.
    """
    auto = _auto_endpoints(graph)
    root = root or auto["root"]
    deep_node = deep_node or auto["deep_node"]
    flow_source = flow_source or auto["flow_source"]
    flow_target = flow_target or auto["flow_target"]

    report = _build_report(
        graph, root, deep_node, flow_source, flow_target, bottleneck_threshold
    )
    if do_print:
        print(report)
    return report


def _build_report(
    graph: OrgGraph,
    root: str,
    deep_node: str,
    flow_source: str,
    flow_target: str,
    bottleneck_threshold: float = 0.15,
) -> str:
    """Assemble the textual diagnosis (the algorithmic heart)."""
    lines: list[str] = []
    lines.append("=" * 60)
    lines.append("   OrgaLego diagnosis")
    lines.append("=" * 60)
    lines.append(f"Graph: {len(graph)} entities, {len(graph.edges)} relations.")

    # --- Population counts (by node_type and role_family) ---
    n_people = sum(1 for n in graph.nodes.values() if n.node_type == "person")
    n_inst = sum(
        1
        for n in graph.nodes.values()
        if n.node_type in ("organization", "division", "team", "support")
    )
    n_contributors = sum(
        1 for n in graph.nodes.values() if n.role_family == "contributor"
    )
    n_members = sum(
        1 for n in graph.nodes.values() if n.role_family in ("member", "senior_member")
    )
    n_representatives = sum(
        1 for n in graph.nodes.values() if n.role_family == "representative"
    )
    n_leads = sum(1 for n in graph.nodes.values() if n.role_family == "lead")
    lines.append(
        f"Population: {n_people} people, {n_inst} structural nodes "
        f"(organization / divisions / teams / support) | "
        f"{n_contributors} contributors, {n_members} members, "
        f"{n_representatives} representatives, {n_leads} leads."
    )
    lines.append(
        f"Rank bands: {len(graph.get_band_nodes('top'))} at the top, "
        f"{len(graph.get_band_nodes('intermediate'))} intermediate, "
        f"{len(graph.get_band_nodes('base'))} at the base."
    )
    lines.append("")

    # --- 1. BFS: hierarchical distance ---
    lines.append("[1] BFS - hierarchical distance")
    result = bfs(graph, root)
    path = result.path_to(deep_node)
    dist = result.distances.get(deep_node)
    if path and dist is not None:
        readable = " -> ".join(_label(graph, n) for n in path)
        lines.append(
            f"    {_label(graph, root)} -> {_label(graph, deep_node)} : distance {dist}"
        )
        lines.append(f"    Path: {readable}")
        lines.append(
            f"    Interpretation: {_label(graph, deep_node)} is {dist} "
            f"relation(s) away from top management."
        )
    else:
        lines.append(
            f"    {_label(graph, deep_node)} is not reachable from top management."
        )
    lines.append("")

    # --- 2. Dijkstra: coordination cost ---
    lines.append("[2] Dijkstra - least costly communication path")
    # Communication channels are symmetric: we answer this query on the
    # undirected view so a contributor can reach a lead even though the
    # formal authority graph is strictly top-down.
    comm_graph = graph.as_undirected()
    p, cost = shortest_path(comm_graph, flow_source, flow_target)
    if p:
        readable = " -> ".join(_label(graph, n) for n in p)
        lines.append(
            f"    {_label(graph, flow_source)} -> {_label(graph, flow_target)} :"
        )
        lines.append(f"    {readable}")
        lines.append(f"    Total cost: {round(cost, 2)}")
        if len(p) > 2:
            relays = ", ".join(_label(graph, n) for n in p[1:-1])
            lines.append(
                f"    Interpretation: communication must go through {relays}. "
                f"A direct link would reduce this cost."
            )
    else:
        lines.append(
            f"    No path between {_label(graph, flow_source)} and {_label(graph, flow_target)}."
        )
    lines.append("")

    # --- 3. Kosaraju: dependency loops ---
    lines.append("[3] Kosaraju - dependency loops")
    loops = feedback_loops(graph)
    if loops:
        for comp in loops:
            members = ", ".join(_label(graph, n) for n in comp)
            lines.append(f"    Loop: {{{members}}}")
        lines.append(
            "    Interpretation: within each loop, entities depend on one "
            "another mutually, which prevents a clear order of work."
        )
    else:
        lines.append("    No dependency loop. The directed graph is acyclic.")
    lines.append("")

    # --- 4. Kruskal: minimal skeleton ---
    lines.append("[4] Kruskal - minimal coordination skeleton")
    mst = kruskal(graph)
    total = mst.total_weight()
    is_spanning = len(mst.edges) == len(mst) - 1 if len(mst) > 0 else True
    lines.append(f"    Total cost of the skeleton: {total}")
    lines.append(f"    Kept relations ({len(mst.edges)}):")
    for e in mst.edges:
        lines.append(
            f"      {_label(graph, e.source)} -- {_label(graph, e.target)}  (cost {round(e.weight, 3)})"
        )
    if not is_spanning:
        lines.append(
            "    Warning: the graph is not connected, some entities are isolated."
        )
    else:
        lines.append(
            "    Interpretation: these are the relations needed to keep the "
            "organization connected."
        )
    lines.append("")

    # --- 5. Betweenness: bottlenecks ---
    lines.append("[5] Betweenness - bottlenecks")
    scores = betweenness_centrality(graph)
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    for node_id, score in ranked[:5]:
        lines.append(f"    {_label(graph, node_id):<14} score {score}")
    lines.append("")
    flagged = [nid for nid, s in ranked if s > bottleneck_threshold]
    if flagged:
        for nid in flagged:
            lines.append(
                f"    {_label(graph, nid)} is a possible bottleneck "
                f"(score {scores[nid]} > threshold {bottleneck_threshold})."
            )
    else:
        lines.append("    No entity exceeds the bottleneck threshold.")
    lines.append("")
    lines.append("=" * 60)

    return "\n".join(lines)


# ===========================================================================
# Per-algorithm wrappers (notebook-facing API)
# ---------------------------------------------------------------------------
# Each wrapper is a thin, modular call: it takes the graph and the relevant
# arguments, runs ONE hand-coded algorithm (imported from orgalego.algorithms),
# prints a readable "result + interpretation" block, and returns the raw
# result so it can be reused programmatically. The algorithms themselves are
# NOT implemented here.
# ===========================================================================

from orgalego.algorithms.kosaraju import kosaraju


def _name(graph: OrgGraph, node_id) -> str:
    """'<id> (<label>)' for compact, unambiguous display."""
    node = graph.nodes.get(node_id)
    return f"{node_id} ({node.label})" if node else str(node_id)


def run_bfs_diagnosis(graph: OrgGraph, source, target, do_print: bool = True):
    """BFS: hierarchical distance (number of hops) between source and target.

    Measured on the undirected view: a communication channel is symmetric.
    Returns (distance, path) and prints an interpretation.
    """
    comm = graph.as_undirected()
    result = bfs(comm, source)
    distance = result.distances.get(target)
    path = result.path_to(target)
    if do_print:
        print(f"BFS  | source={source}  target={target}")
        print(f"  {_name(graph, source)}  ->  {_name(graph, target)}")
        if distance is None:
            print("  Unreachable.")
        else:
            readable = " -> ".join(graph.nodes[n].label for n in path)
            print(f"  Distance: {distance} hop(s)")
            print(f"  Path: {readable}")
            print(
                f"  Interpretation: {graph.nodes[target].label} is {distance} "
                f"relation(s) away from {graph.nodes[source].label}."
            )
    return distance, path


def run_dijkstra_diagnosis(graph: OrgGraph, source, target, do_print: bool = True):
    """Dijkstra: least costly weighted communication path source -> target.

    Measured on the undirected view. Returns (path, cost).
    """
    comm = graph.as_undirected()
    path, cost = shortest_path(comm, source, target)
    if do_print:
        print(f"Dijkstra  | source={source}  target={target}")
        if path is None:
            print("  No path.")
        else:
            print(f"  Total cost: {round(cost, 2)}")
            print("  Path:")
            for nid in path:
                n = graph.nodes[nid]
                print(f"    {nid} -> {n.label} ({n.role_family})")
            if len(path) > 2:
                relays = ", ".join(graph.nodes[n].label for n in path[1:-1])
                print(f"  Interpretation: communication must go through {relays}.")
    return path, cost


def run_kosaraju_diagnosis(graph: OrgGraph, do_print: bool = True):
    """Kosaraju: strongly connected components on the DIRECTED master graph.

    Returns the list of components (each a list of node ids).
    """
    components = kosaraju(graph)
    loops = [c for c in components if len(c) > 1]
    if do_print:
        print(f"Kosaraju  | {len(components)} components, {len(loops)} loop(s)")
        for comp in loops:
            print("  Loop:", [graph.nodes[n].label for n in comp])
        if loops:
            print(
                "  Interpretation: inside each loop, members depend on one "
                "another mutually (e.g. a cohort: representative <-> contributors)."
            )
        else:
            print("  No dependency loop: the directed graph is acyclic.")
    return components


def run_kruskal_diagnosis(
    graph: OrgGraph,
    do_print: bool = True,
    root_id: str | None = None,
    max_depth: int = 9,
    max_children: int = 12,
):
    """Kruskal: minimal coordination skeleton (MST) on the undirected view.

    Returns (mst, total_weight); mst is an OrgGraph.
    """
    comm = graph.as_undirected()
    mst = kruskal(comm)
    total = mst.total_weight()

    original_edges = len(comm.edges)
    kept_edges = len(mst.edges)
    removed_edges = original_edges - kept_edges

    if do_print:
        print(
            f"Kruskal | original edges: {original_edges} | "
            f"kept edges: {kept_edges} | "
            f"removed edges: {removed_edges} | "
            f"total weight: {total}"
        )

        if root_id is None:
            root_id = max(mst.nodes.keys(), key=lambda nid: graph.nodes[nid].rank)

        print(f"\nMST tree rooted at: {graph.nodes[root_id].label}\n")

        visited = set()

        def print_tree(node_id: str, prefix: str = "", depth: int = 0) -> None:
            visited.add(node_id)
            node = graph.nodes[node_id]

            if depth == 0:
                print(node.label)

            if depth >= max_depth:
                return

            children = [
                (v, weight) for v, weight in mst.neighbors(node_id) if v not in visited
            ]

            children.sort(
                key=lambda x: (-graph.nodes[x[0]].rank, graph.nodes[x[0]].label)
            )

            shown_children = children[:max_children]

            for i, (child_id, weight) in enumerate(shown_children):
                is_last = i == len(shown_children) - 1 and len(children) <= max_children

                connector = "└── " if is_last else "├── "
                next_prefix = prefix + ("    " if is_last else "│   ")

                child = graph.nodes[child_id]

                print(
                    f"{prefix}{connector}{child.label} "
                    f"(weight={round(weight, 3)}, rank={child.rank})"
                )

                print_tree(child_id, next_prefix, depth + 1)

            if len(children) > max_children:
                print(f"{prefix}└── ... (+{len(children) - max_children} more)")

        print_tree(root_id)

    return mst, total


def run_betweenness_diagnosis(graph: OrgGraph, top_k: int = 10, do_print: bool = True):
    """Betweenness: the top_k most central nodes (information transit points).

    Computed on the undirected view. Returns the full {id: score} dict.
    """
    scores = betweenness_centrality(graph.as_undirected())
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    if do_print:
        print(f"Betweenness  | top {top_k} most central")
        print(f"  {'ID':>3} | {'Label':24} | {'Role / type':24} | score")
        print("  " + "-" * 64)
        for nid, score in ranked[:top_k]:
            n = graph.nodes[nid]
            kind = n.role_family or n.node_type
            print(f"  {nid:>3} | {n.label:24.24} | {kind:24.24} | {score}")
        print(
            "  Interpretation: high score = frequent transit point, hence a "
            "potential bottleneck if unavailable."
        )
    return scores


def run_louvain_diagnosis(graph: OrgGraph, band=None, do_print: bool = True):
    """Louvain (NetworkX-based): detect communities / silos.

    Returns the {communities, modularity} dict.
    """
    from orgalego.algorithms.louvain_wrapper import detect_silos

    result = detect_silos(graph, band=band)
    if do_print:
        print("Louvain  | community detection (NetworkX)")
        print(f"  Modularity: {result['modularity']}")
        print(f"  {len(result['communities'])} communities:")
        for i, comm in enumerate(result["communities"], 1):
            labels = [graph.nodes[n].label for n in comm if n in graph.nodes]
            print(f"    Community {i} ({len(labels)}): {labels}")
        print(
            "  Interpretation: high modularity = tightly-knit groups loosely "
            "linked to each other (silos)."
        )
    return result
