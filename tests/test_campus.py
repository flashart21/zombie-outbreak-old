import json

import pytest

from zombie.campus import load_campus


def test_real_campus_loads():
    graph = load_campus("data/campus.json")
    assert graph.number_of_nodes() == 21
    assert graph.number_of_edges() == 28
    assert graph.nodes["cafeteria"]["students"] > 0


def test_missing_file_raises():
    with pytest.raises(ValueError):
        load_campus("data/does_not_exist.json")


def test_unknown_building_raises(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"nodes": [{"id": "a", "name": "A", "students": 1}],
                               "edges": [["a", "ghost"]]}))
    with pytest.raises(ValueError):
        load_campus(bad)
