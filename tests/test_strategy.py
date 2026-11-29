import networkx as nx

from zombie.campus import load_campus
from zombie.strategy import STRATEGIES, advice, compare


def test_advice_on_a_star_is_the_centre():
    star = nx.star_graph(5)
    assert advice(star, k=1) == [0]


def test_compare_returns_every_strategy():
    graph = load_campus("data/campus.json")
    results = compare(graph, "amphis", p=0.5, runs=30)
    assert list(results) == STRATEGIES
    assert results["3 most central buildings"]["saved"] > results["No quarantine"]["saved"]
