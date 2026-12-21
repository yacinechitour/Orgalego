"""The figures quoted in the README come from these tests."""

from collections import Counter


def test_dataset_size(master):
    assert len(master) == 623
    assert len(master.edges) == 1512
    assert master.validate() == []


def test_dataset_composition(master):
    types = Counter(n.node_type for n in master.nodes.values())
    assert types == {
        "organization": 1,
        "division": 8,
        "team": 35,
        "support": 19,
        "person": 560,
    }


def test_dataset_multi_affiliated_people(master):
    people = [n for n in master.nodes.values() if n.node_type == "person"]
    assert sum(1 for n in people if len(n.role_title) > 1) == 65
