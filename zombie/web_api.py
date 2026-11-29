"""Small bridge between the browser game (web/game.js) and the Python logic.

The page runs this file with Pyodide. Every function returns a JSON string,
so JavaScript can read the result with JSON.parse.
"""

import json

from zombie import game
from zombie.campus import load_campus
from zombie.events import load_events
from zombie.strategy import advice, compare

GRAPH = load_campus("data/campus.json")
EVENTS = load_events("data/events.json")
TOTAL = sum(GRAPH.nodes[n]["students"] for n in GRAPH)
NIGHT = None


def campus():
    """Buildings and paths, to draw the map."""
    nodes = [{"id": n, **GRAPH.nodes[n]} for n in GRAPH]
    return json.dumps({"nodes": nodes, "edges": [list(e) for e in GRAPH.edges],
                       "total": TOTAL, "dawn": game.DAWN})


def new_night(seed, difficulty):
    """Start a new night with a hidden patient zero."""
    global NIGHT
    NIGHT = game.new_night(GRAPH, seed, difficulty)
    return snapshot({}, None)


def place_barricade(node):
    """The player spends a plank on a building."""
    result = game.barricade(NIGHT, node)
    return snapshot({}, None, result)


def next_hour():
    """Play one hour, with maybe a random event first."""
    message, boosted = game.random_event(NIGHT, EVENTS)
    report = game.play_hour(NIGHT, boosted)
    return snapshot(report, message)


def snapshot(report, message, result=None):
    removed = [list(e) for e in GRAPH.edges if not NIGHT.graph.has_edge(*e)]
    visible = game.visible_status(NIGHT)
    saved = sum(GRAPH.nodes[n]["students"] for n, s in visible.items() if s != game.ZOMBIE)
    return json.dumps({
        "status": visible, "barricades": NIGHT.barricades, "planks": NIGHT.planks,
        "hour": NIGHT.hour, "over": NIGHT.over, "saved": saved if not NIGHT.over else game.saved(NIGHT),
        "total": TOTAL, "report": report, "message": message, "result": result,
        "blocked": removed, "patient_zero": NIGHT.patient_zero if NIGHT.hour > 0 else None,
    })


def tip(exclude=None):
    """The 3 most central buildings: where most shortest paths go through."""
    return json.dumps(advice(GRAPH, 3, exclude=[exclude] if exclude else []))


def simulate_strategies(start_node, p, seed, runs=100):
    """Science mode: Monte Carlo comparison of 3 fixed quarantine strategies."""
    results = compare(GRAPH, start_node, p, runs=runs, seed=seed)
    return json.dumps({name: round(r["saved"]) for name, r in results.items()})
