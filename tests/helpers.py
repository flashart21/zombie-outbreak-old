import networkx as nx


def small_campus(n=4):
    """A line of n buildings a0 - a1 - ... with 10 students each."""
    graph = nx.path_graph([f"a{i}" for i in range(n)])
    for node in graph:
        graph.nodes[node].update(name=node.upper(), students=10)
    return graph
