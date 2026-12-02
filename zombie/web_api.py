"""Small bridge between the browser game (web/game.js) and the Python logic.

The page runs this file with Pyodide. Every function returns a JSON string,
so JavaScript can read the result with JSON.parse.
"""

import json

from zombie import debrief, game
from zombie.campus import load_campus
from zombie.events import load_events
from zombie.strategy import advice, compare

GRAPH = load_campus("data/campus.json")
EVENTS = load_events("data/events.json")
with open("data/levels.json", encoding="utf-8") as f:
    LEVELS = {level["id"]: level for level in json.load(f)}
TOTAL = sum(GRAPH.nodes[n]["students"] for n in GRAPH)
NIGHT = None
LEVEL = None      # the level being played
MAP = GRAPH       # the part of the campus used by this level
BEST = None       # the best defense found for this night (see zombie/debrief.py)
CURVE = []        # students alive after each hour, for the debrief chart
HISTORY = []      # what happened each hour, for the key moments


def campus():
    """Buildings and paths, to draw the map."""
    nodes = [{"id": n, **GRAPH.nodes[n]} for n in GRAPH]
    return json.dumps({"nodes": nodes, "edges": [list(e) for e in GRAPH.edges],
                       "total": TOTAL, "dawn": game.DAWN})


def levels():
    """The campaign: name, map, lesson, goal and rules of each level."""
    return json.dumps(list(LEVELS.values()))


def new_night(seed, level_id):
    """Start a level. Each level plays on its own part of the campus."""
    global NIGHT, LEVEL, MAP, BEST, CURVE, HISTORY
    LEVEL = LEVELS[level_id]
    MAP = GRAPH if LEVEL["buildings"] == "all" else GRAPH.subgraph(LEVEL["buildings"]).copy()
    NIGHT = game.new_night(MAP, seed, patient_zero=LEVEL["patient_zero"], rules=LEVEL["rules"])
    BEST = debrief.best_defense(MAP, LEVEL, NIGHT.patient_zero, seed, events=EVENTS)
    CURVE, HISTORY = [debrief.alive(NIGHT)], []
    return snapshot({}, None)


def place_barricade(node):
    """The player spends a plank on a building."""
    result = game.barricade(NIGHT, node)
    return snapshot({}, None, result)


def heal_building(node):
    """Cure an infected building and return the updated snapshot."""
    result = game.heal(NIGHT, node)
    return snapshot({}, None, result)


def next_hour():
    """Play one hour: maybe a random event, the hour itself, then the level's twist."""
    before = dict(NIGHT.barricades)
    zombies_before = {n for n, s in NIGHT.status.items() if s == game.ZOMBIE}
    report, message, twist, warning = game.play_turn(NIGHT, LEVEL, EVENTS)
    report["twist"], report["warning"] = twist, warning
    CURVE.append(debrief.alive(NIGHT))
    # Buildings lost this hour (at dawn, bitten buildings are lost too).
    lost_now = sorted(n for n, s in NIGHT.status.items() if s == game.ZOMBIE and n not in zombies_before)
    HISTORY.append({"hour": NIGHT.hour, "turned": lost_now, "barricades": before,
                    "lost": CURVE[-2] - CURVE[-1]})
    return snapshot(report, message)


def dawn_debrief():
    """The end-of-night debrief: 3 curves, key moments, and the best night to replay."""
    total = sum(MAP.nodes[n]["students"] for n in MAP)
    return json.dumps({"mine": CURVE, "best": BEST["best"], "nothing": BEST["nothing"],
                       "total": total, "policy": BEST["policy"], "replay": BEST["replay"],
                       "moments": debrief.key_moments(HISTORY, MAP.nodes)})


def snapshot(report, message, result=None):
    removed = [list(e) for e in MAP.edges if not NIGHT.graph.has_edge(*e)]
    visible = game.visible_status(NIGHT)
    final_saved = game.saved(NIGHT) if NIGHT.over else sum(
        MAP.nodes[n]["students"] for n, s in visible.items() if s != game.ZOMBIE
    )
    total = sum(MAP.nodes[n]["students"] for n in MAP)
    # Compute stars from Python when the night is over so the browser uses the
    # authoritative rule (Requirement 9.2).
    pct = round(100 * final_saved / total) if total else 0
    best_pct = round(100 * BEST["best"][-1] / total) if total else 0
    star_count = debrief.stars(pct, LEVEL["goal"], best_pct) if NIGHT.over else None
    return json.dumps({
        "status": visible, "barricades": NIGHT.barricades, "planks": NIGHT.planks,
        "medkits": NIGHT.medkits,
        "hour": NIGHT.hour, "over": NIGHT.over, "saved": final_saved,
        "total": total, "level": LEVEL["id"], "dawn": NIGHT.rules.get("dawn", game.DAWN),
        "goal": LEVEL["goal"], "report": report, "message": message, "result": result,
        "blocked": removed, "patient_zero": NIGHT.patient_zero if NIGHT.hour > 0 or not NIGHT.rules.get("hidden", True) else None,
        "hunted": NIGHT.hunted or None, "dark": NIGHT.hour < NIGHT.dark_until,
        "stars": star_count, "targets": debrief.targets(LEVEL["goal"], best_pct),
    })


def tip(exclude=None):
    """The 3 most central buildings: where most shortest paths go through."""
    return json.dumps(advice(GRAPH, 3, exclude=[exclude] if exclude else []))


def simulate_strategies(start_node, p, seed, runs=100):
    """Science mode: Monte Carlo comparison of 3 fixed quarantine strategies."""
    results = compare(GRAPH, start_node, p, runs=runs, seed=seed)
    return json.dumps({name: round(r["saved"]) for name, r in results.items()})
