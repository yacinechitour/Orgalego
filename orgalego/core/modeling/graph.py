from orgalego.core.modeling.edge import Edge
from orgalego.core.modeling.node import Node


class OrgGraph:
    def __init__(self) -> None:
        self.nodes: dict[str, Node] = {}
        self.edges: list[Edge] = []
        self.adjacency: dict[str, list[tuple[str, float]]] = {}

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    def add_node(self, node: Node) -> None:
        """Add a node. Raises if the identifier already exists."""
        if node.id in self.nodes:
            raise ValueError(f"Node '{node.id}' already exists.")
        self.nodes[node.id] = node
        self.adjacency.setdefault(node.id, [])

    def add_edge(self, edge=None, target=None, *, weight=1.0, directed=False) -> None:
        """Add an edge after checking that both endpoints exist.

        Two calling styles are accepted:
            graph.add_edge(Edge(source, target, ...))        # object style
            graph.add_edge(source, target, weight=...)       # shortcut style

        The cost (= edge weight) is stored in the adjacency.
        """
        # Shortcut style: first two positional args are the endpoints.
        if not isinstance(edge, Edge):
            edge = Edge(source=edge, target=target, weight=weight, directed=directed)

        if edge.source not in self.nodes:
            raise ValueError(f"Edge to unknown node: '{edge.source}'.")
        if edge.target not in self.nodes:
            raise ValueError(f"Edge to unknown node: '{edge.target}'.")

        self.edges.append(edge)
        self.adjacency[edge.source].append((edge.target, edge.weight))
        if not edge.directed:
            self.adjacency[edge.target].append((edge.source, edge.weight))

    def remove_node(self, node_id) -> None:
        """Remove a node and every edge touching it (rebuilds the adjacency)."""
        if node_id not in self.nodes:
            raise ValueError(f"Unknown node: '{node_id}'.")
        del self.nodes[node_id]
        self.edges = [
            e for e in self.edges if e.source != node_id and e.target != node_id
        ]
        # Rebuild the adjacency from scratch to stay consistent.
        self.adjacency = {nid: [] for nid in self.nodes}
        kept = self.edges
        self.edges = []
        for e in kept:
            self.add_edge(e)

    # ------------------------------------------------------------------
    # Basic access
    # ------------------------------------------------------------------

    def neighbors(self, node_id: str) -> list[tuple[str, float]]:
        """Outgoing neighbors of node_id: list of (neighbor, cost)."""
        return self.adjacency.get(node_id, [])

    def node_ids(self) -> list[str]:
        """List of all node identifiers."""
        return list(self.nodes.keys())

    def workload(self, node_id: str) -> float:

        total = 0.0
        for e in self.edges:
            if e.target == node_id or (not e.directed and e.source == node_id):
                total += e.weight
        return round(total, 3)

    def total_weight(self) -> float:
        # Sum of all edge weights (e.g. the total cost of an MST graph).
        return round(sum(edge.weight for edge in self.edges), 4)

    def __len__(self) -> int:
        return len(self.nodes)

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate(self) -> list[str]:

        problems: list[str] = []

        for nid, node in self.nodes.items():
            if not (0 <= node.rank <= 10):
                problems.append(f"Node '{nid}': invalid rank ({node.rank}).")

        for nid in self.nodes:
            if not self.adjacency.get(nid):
                has_incoming = any(
                    t == nid for u in self.adjacency for (t, _) in self.adjacency[u]
                )
                if not has_incoming:
                    problems.append(f"Isolated node (no edge): '{nid}'.")

        return problems

    # ------------------------------------------------------------------
    # Projections by rank band
    # ------------------------------------------------------------------

    def get_band_nodes(self, band: str) -> list[str]:
        """Identifiers of nodes belonging to a rank band.

        band must be 'base', 'intermediate' or 'top'.
        """
        return [nid for nid, node in self.nodes.items() if node.band == band]

    def as_undirected(self) -> "OrgGraph":
        """Copy of the graph where every edge is made undirected.

        Useful for communication-style queries: a communication channel works
        in both directions regardless of the formal (directed) authority. The
        directed master graph is left untouched, so Kosaraju keeps seeing the
        real orientation.
        """
        g = OrgGraph()
        for node in self.nodes.values():
            g.add_node(node)
        for edge in self.edges:
            g.add_edge(
                Edge(
                    source=edge.source,
                    target=edge.target,
                    weight=edge.weight,
                    directed=False,
                )
            )
        return g
