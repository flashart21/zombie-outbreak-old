"""Load the campus graph from a JSON file."""

import json

import networkx as nx


def load_campus(path):
    """Read the campus JSON file and return it as a NetworkX graph.

    Each node keeps its attributes: name, students, x, y and zone.
    Raises ValueError with a clear message if the file is invalid.
    """
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Cannot read campus file {path}: {error}") from error

    if "nodes" not in data or "edges" not in data:
        raise ValueError("Campus file must contain 'nodes' and 'edges'.")

    graph = nx.Graph()
    for node in data["nodes"]:
        attributes = {key: value for key, value in node.items() if key != "id"}
        graph.add_node(node["id"], **attributes)

    for a, b in data["edges"]:
        # An edge must only link buildings that exist.
        if a not in graph or b not in graph:
            raise ValueError(f"Edge {a} - {b} uses an unknown building.")
        graph.add_edge(a, b)

    return graph
