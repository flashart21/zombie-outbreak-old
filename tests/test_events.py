from tests.helpers import small_campus
from zombie.events import draw_event, load_events
from zombie.simulation import new_simulation

EVENTS = load_events("data/events.json")


def test_no_event_when_chance_is_zero():
    sim = new_simulation(small_campus(), "a0", p=0.5)
    assert draw_event(sim, EVENTS, chance=0) == (None, None)


def test_same_seed_same_event():
    first = draw_event(new_simulation(small_campus(), "a0", 0.5, seed=7), EVENTS, chance=1)
    second = draw_event(new_simulation(small_campus(), "a0", 0.5, seed=7), EVENTS, chance=1)
    assert first == second


def test_blocked_path_is_removed():
    sim = new_simulation(small_campus(), "a0", p=0.5)
    block = [e for e in EVENTS if e["type"] == "block_path"]
    before = sim.graph.number_of_edges()
    message, boosted = draw_event(sim, block, chance=1)
    assert message and boosted is None
    assert sim.graph.number_of_edges() == before - 1


def test_crowded_returns_a_human_building():
    sim = new_simulation(small_campus(), "a0", p=0.5)
    crowded = [e for e in EVENTS if e["type"] == "crowded"]
    message, boosted = draw_event(sim, crowded, chance=1)
    assert sim.state[boosted] == "human"
