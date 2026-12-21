from dataclasses import dataclass, field

# Node identifiers are normalized to strings at load time.
NodeId = str


def rank_band(rank: float) -> str:

    if 0 <= rank < 4:
        return "base"
    if 4 <= rank < 7:
        return "intermediate"
    if 7 <= rank <= 10:
        return "top"
    raise ValueError(f"rank must be between 0 and 10 (got {rank}).")


@dataclass
class Node:

    id: NodeId
    label: str
    rank: float
    node_type: str = "entity"
    workload: float = 0.0
    group_key: str | None = None
    unit_axis: str = ""
    financial_flow: float = 0.0
    attributes: dict = field(default_factory=dict)
    role_family: str = ""
    role_title: str = ""

    def __post_init__(self) -> None:
        if not (0 <= self.rank <= 10):
            raise ValueError(
                f"Invalid rank for node '{self.id}': {self.rank}. "
                f"rank must be between 0 (base) and 10 (top)."
            )

    @property
    def band(self) -> str:
        """Logical band of the node ('base', 'intermediate' or 'top')."""
        return rank_band(self.rank)
