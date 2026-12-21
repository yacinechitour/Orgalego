from orgalego.core.modeling.graph import OrgGraph


def betweenness_centrality(
    graph: OrgGraph,
    normalized: bool = True,
    weighted: bool = True,
) -> dict[str, float]:
    """Betweenness centrality, weighted by default.

    The edge weight is the workload carried by a relation, i.e. its cost of
    traversal -- exactly the cost Dijkstra uses. NetworkX interprets the
    `weight` attribute as a distance (a heavier relation is a longer path),
    so passing it makes the shortest paths underlying the centrality
    consistent with Dijkstra instead of merely counting hops.

    Set `weighted=False` to fall back to the pure hop-count centrality.
    """
    import networkx as nx

    # Build a NetworkX graph that preserves our orientation.
    directed = any(e.directed for e in graph.edges)
    nxg = nx.DiGraph() if directed else nx.Graph()
    for nid in graph.node_ids():
        nxg.add_node(nid)

    for e in graph.edges:
        # In a directed graph A -> B and B -> A are distinct edges, each
        # keeping its own weight. In an undirected graph the two opposite
        # flows collapse onto the same edge, so we sum their weights to keep
        # the real strength of the link (consistent with Kruskal / Louvain).
        if nxg.has_edge(e.source, e.target):
            nxg[e.source][e.target]["weight"] += e.weight
        else:
            nxg.add_edge(e.source, e.target, weight=e.weight)
        if not e.directed and directed:
            # an undirected relation inside a DiGraph needs the reverse too
            if nxg.has_edge(e.target, e.source):
                nxg[e.target][e.source]["weight"] += e.weight
            else:
                nxg.add_edge(e.target, e.source, weight=e.weight)

    weight_attr = "weight" if weighted else None
    scores = nx.betweenness_centrality(
        nxg, normalized=normalized, weight=weight_attr
    )
    return {nid: round(score, 4) for nid, score in scores.items()}
