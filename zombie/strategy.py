"""Which buildings to close, and how much each strategy helps."""

import random

import networkx as nx

from zombie.simulation import new_simulation, run_to_end, students_saved

STRATEGIES = ["No quarantine", "3 random buildings", "3 most central buildings"]


def advice(graph, k=3, exclude=()):
    """The k buildings with the highest betweenness centrality.

    Many shortest paths go through them, so closing them cuts the most
    routes the infection could take.
    """
    centrality = nx.betweenness_centrality(graph)
    ranked = sorted(centrality, key=lambda node: (-centrality[node], node))
    return [node for node in ranked if node not in exclude][:k]


def pick_quarantine(strategy, graph, start, rng):
    """The buildings a given strategy closes."""
    if strategy == "No quarantine":
        return []
    if strategy == "3 random buildings":
        candidates = sorted(node for node in graph if node != start)
        return rng.sample(candidates, 3)
    return advice(graph, 3, exclude=[start])


def compare(graph, start, p, runs=100, seed=0):
    """Run each strategy `runs` times (Monte Carlo) and average the results.

    Returns {strategy: {"saved": average students saved,
                        "curve": average zombie buildings per turn}}.
    """
    rng = random.Random(seed)
    results = {}
    for strategy in STRATEGIES:
        saved, curves = [], []
        for run in range(runs):
            closed = pick_quarantine(strategy, graph, start, rng)
            sim = new_simulation(graph, start, p, closed, seed=rng.randrange(10**9))
            run_to_end(sim)
            saved.append(students_saved(sim))
            curves.append(sim.history)
        results[strategy] = {"saved": sum(saved) / runs, "curve": average_curve(curves)}
    return results


def average_curve(curves):
    """Average several zombie curves of different lengths, turn by turn.

    A finished run keeps its last value for the following turns.
    """
    length = max(len(curve) for curve in curves)
    padded = [curve + [curve[-1]] * (length - len(curve)) for curve in curves]
    return [sum(values) / len(values) for values in zip(*padded)]
