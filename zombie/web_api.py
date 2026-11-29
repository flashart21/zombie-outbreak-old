"""Small bridge between the browser game (web/game.js) and the Python logic.

The page runs this file with Pyodide. Every function returns a JSON string,
so JavaScript can read the result with JSON.parse.
"""

import json
import random

from zombie.campus import load_campus
from zombie.events import draw_event, load_events
from zombie.simulation import ZOMBIE, new_simulation, step, students_saved
from zombie.strategy import advice, compare

GRAPH = load_campus("data/campus.json")
EVENTS = load_events("data/events.json")
TOTAL = sum(GRAPH.nodes[n]["students"] for n in GRAPH)
SIM = None


def campus():
    """Buildings and paths, to draw the map."""
    nodes = [{"id": n, **GRAPH.nodes[n]} for n in GRAPH]
    return json.dumps({"nodes": nodes, "edges": [list(e) for e in GRAPH.edges], "total": TOTAL})


def patient_zero(seed):
    """The building where the outbreak starts tonight."""
    return json.dumps(random.Random(seed).choice(sorted(GRAPH)))


def start(start_node, p, closed, seed):
    """Start the night with the player's barricades."""
    global SIM
    SIM = new_simulation(GRAPH, start_node, p, list(closed), seed)
    return snapshot([start_node], None)


def next_turn():
    """Play one turn, with maybe a random event first."""
    message, boosted = draw_event(SIM, EVENTS)
    new = step(SIM, boosted)
    return snapshot(new, message)


def snapshot(new, message):
    removed = [list(e) for e in GRAPH.edges if not SIM.graph.has_edge(*e)]
    return json.dumps({
        "state": SIM.state, "new": new, "message": message, "turn": SIM.turn,
        "saved": students_saved(SIM), "total": TOTAL, "over": SIM.over,
        "zombies": sum(1 for s in SIM.state.values() if s == ZOMBIE), "blocked": removed,
    })


def tip(start_node):
    """The 3 most central buildings (patient zero excluded)."""
    return json.dumps(advice(GRAPH, 3, exclude=[start_node]))


def simulate_strategies(start_node, p, seed, runs=100):
    """Monte Carlo comparison of the 3 strategies."""
    results = compare(GRAPH, start_node, p, runs=runs, seed=seed)
    return json.dumps({name: round(r["saved"]) for name, r in results.items()})
