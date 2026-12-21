from collections import deque
from dataclasses import dataclass, field

from orgalego.core.modeling.graph import OrgGraph


@dataclass
class BFSResult:

    source: str
    distances: dict[str, int] = field(default_factory=dict)
    parents: dict[str, str | None] = field(default_factory=dict)

    def path_to(self, target: str) -> list[str] | None:

        if target not in self.distances:
            return None
        
        path = []
        current: str | None = target

        while current is not None:
            path.append(current)
            current = self.parents.get(current)
            
        path.reverse()
        return path


def bfs(graph: OrgGraph, source: str) -> BFSResult:

    if source not in graph.nodes:
        raise ValueError(f"Unknown source: '{source}'.")

    result = BFSResult(source=source)
    result.distances[source] = 0
    result.parents[source] = None

    queue: deque[str] = deque([source])
    
    while queue:

        u = queue.popleft()
        du = result.distances[u]

        for (v, _cost) in graph.neighbors(u):
            if v not in result.distances: 
                result.distances[v] = du + 1
                result.parents[v] = u
                queue.append(v)

    return result


def hierarchical_distance(graph: OrgGraph, source: str, target: str) -> int | None:
    
    return bfs(graph, source).distances.get(target)
