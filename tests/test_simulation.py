import networkx as nx
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tests.helpers import small_campus
from zombie.simulation import (QUARANTINE, ZOMBIE, new_simulation, run_to_end,
                               step, students_saved)


def test_p_zero_nothing_spreads():
    sim = run_to_end(new_simulation(small_campus(), "a0", p=0))
    assert [n for n, s in sim.state.items() if s == ZOMBIE] == ["a0"]
    assert students_saved(sim) == 30


def test_p_one_everything_spreads():
    sim = run_to_end(new_simulation(small_campus(), "a0", p=1))
    assert all(s == ZOMBIE for s in sim.state.values())
    assert sim.history == [1, 2, 3, 4]  # one new building per turn on a line


def test_quarantine_blocks_the_line():
    sim = run_to_end(new_simulation(small_campus(), "a0", p=1, quarantined=["a1"]))
    assert sim.state["a1"] == QUARANTINE
    assert sim.state["a2"] != ZOMBIE


def test_patient_zero_cannot_be_quarantined():
    with pytest.raises(ValueError):
        new_simulation(small_campus(), "a0", p=0.5, quarantined=["a0"])


def test_step_after_end_does_nothing():
    sim = run_to_end(new_simulation(small_campus(), "a0", p=1))
    assert step(sim) == []


# Property-based tests: hypothesis tries many random graphs and settings.
graphs = st.integers(min_value=2, max_value=15).flatmap(
    lambda n: st.integers(0, 10_000).map(lambda s: _random_graph(n, s)))


def _random_graph(n, seed):
    graph = nx.gnp_random_graph(n, 0.4, seed=seed)
    graph = nx.relabel_nodes(graph, {i: f"b{i}" for i in graph})
    for node in graph:
        graph.nodes[node].update(name=node, students=5)
    return graph


@settings(max_examples=200)
@given(graphs, st.floats(0, 1), st.integers(0, 10**6), st.data())
def test_properties(graph, p, seed, data):
    nodes = sorted(graph)
    start = data.draw(st.sampled_from(nodes))
    others = [n for n in nodes if n != start]
    closed = data.draw(st.lists(st.sampled_from(others), max_size=3, unique=True)) if others else []

    sim = run_to_end(new_simulation(graph, start, p, closed, seed=seed))
    again = run_to_end(new_simulation(graph, start, p, closed, seed=seed))

    # 1. A quarantined building never becomes a zombie.
    assert all(sim.state[n] == QUARANTINE for n in closed)
    # 2. The number of zombies never goes down.
    assert sim.history == sorted(sim.history)
    # 3. The same seed always gives the same run.
    assert sim.state == again.state and sim.history == again.history


@settings(max_examples=100)
@given(graphs, st.integers(0, 10**6))
def test_p_one_infects_the_whole_component(graph, seed):
    start = sorted(graph)[0]
    sim = run_to_end(new_simulation(graph, start, p=1, seed=seed))
    component = nx.node_connected_component(graph, start)
    assert {n for n, s in sim.state.items() if s == ZOMBIE} == component
