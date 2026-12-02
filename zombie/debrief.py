"""The dawn debrief: how did the player do, compared with doing nothing
and with the best defense the computer can find for the same night?

The computer plays the level many times with simple strategies (policies),
using the same rules as the player (`game.play_turn`), and keeps the best one.
"""

import random

from zombie import game

# A policy = which threatened building gets the next plank, and how many
# planks to keep in reserve for the level's twist.
POLICIES = {
    "biggest crowd first": {"key": "students", "reserve": 0},
    "crossroads first": {"key": "degree", "reserve": 0},
    "biggest crowd, 1 spare plank": {"key": "students", "reserve": 1},
    "crossroads, 1 spare plank": {"key": "degree", "reserve": 1},
}


def play_policy(night, key, reserve):
    """Spend planks like a careful player, using only what the player can see."""
    if key is None:
        return
    seen = game.visible_status(night)
    for n in sorted(seen, key=lambda n: -night.graph.nodes[n]["students"]):
        if seen[n] == game.INFECTED and night.medkits:
            game.heal(night, n)
    seen = game.visible_status(night)
    danger = {n for n, s in seen.items() if s != game.HUMAN}
    front = sorted({m for n in danger for m in night.graph.neighbors(n) if seen[m] == game.HUMAN})

    def worth(n):
        return night.graph.nodes[n]["students"] if key == "students" else night.graph.degree(n)

    breakable = night.rules.get("break_chance", game.BREAK_CHANCE) > 0
    while night.planks > reserve:
        weak = [n for n in front if breakable and night.barricades.get(n, 9) <= 1 and n not in night.this_hour]
        new = [n for n in front if n not in night.barricades]
        if not (weak or new):
            return
        game.barricade(night, max(weak or new, key=worth))


def alive(night):
    """Students in buildings that have not turned (the curve on the debrief)."""
    return game.saved(night) if night.over else sum(
        night.graph.nodes[n]["students"] for n, s in night.status.items() if s != game.ZOMBIE)


def run(graph, level, seed, patient_zero, key=None, reserve=0, events=(), record=False):
    """Play one whole night with a policy. Returns the curve and, if asked, the frames."""
    night = game.new_night(graph, seed, patient_zero=patient_zero, rules=level["rules"])
    curve, frames = [alive(night)], []
    while not night.over:
        play_policy(night, key, reserve)
        if record:
            frames.append({"hour": night.hour, "barricades": dict(night.barricades),
                           "status": game.visible_status(night)})
        game.play_turn(night, level, events)
        curve.append(alive(night))
    if record:
        frames.append({"hour": night.hour, "barricades": dict(night.barricades), "status": dict(night.status)})
    return curve, frames


def average(curves):
    """Average curve, hour by hour (a night that ended early keeps its last value)."""
    length = max(len(c) for c in curves)
    padded = [c + [c[-1]] * (length - len(c)) for c in curves]
    return [round(sum(values) / len(values)) for values in zip(*padded)]


def best_defense(graph, level, patient_zero, seed=0, runs=12, events=()):
    """For `runs` nights with this patient zero, try every policy and keep the best one each time.

    Returns {"policy": most often best, "best": average curve of the best runs,
    "nothing": average curve with no barricade, "replay": frames of one best night}.
    """
    seeds = [random.Random(seed).randrange(10**9) + i for i in range(runs)]
    best_curves, wins = [], {name: 0 for name in POLICIES}
    for s in seeds:
        tries = {name: run(graph, level, s, patient_zero, events=events, **params)[0]
                 for name, params in POLICIES.items()}
        name = max(tries, key=lambda n: tries[n][-1])
        wins[name] += 1
        best_curves.append(tries[name])
    policy = max(wins, key=wins.get)
    nothing = average([run(graph, level, s, patient_zero, events=events)[0] for s in seeds])
    top = max(range(runs), key=lambda i: best_curves[i][-1])
    replay_policy = max(POLICIES, key=lambda n: run(graph, level, seeds[top], patient_zero, events=events, **POLICIES[n])[0][-1])
    replay = run(graph, level, seeds[top], patient_zero, events=events, record=True, **POLICIES[replay_policy])[1]
    return {"policy": policy, "best": average(best_curves), "nothing": nothing, "replay": replay}


def key_moments(history, names, limit=3):
    """The hours where the player lost the most students, explained in one line each.

    `history` is a list of {"hour", "turned": [...], "barricades": {...}, "lost": int}.
    """
    worst = sorted((h for h in history if h["lost"] > 0), key=lambda h: -h["lost"])[:limit]
    lines = []
    for h in sorted(worst, key=lambda h: h["hour"]):
        fallen = ", ".join(names[n]["name"] for n in h["turned"]) or "Bitten buildings"
        unprotected = [n for n in h["turned"] if n not in h["barricades"]]
        why = " None of them had a barricade." if unprotected and len(unprotected) == len(h["turned"]) else ""
        lines.append(f"Hour {h['hour']}: {fallen} fell, {h['lost']} students lost.{why}")
    return lines


def targets(goal, best_percent):
    """The 3 star targets: the goal, 90% of the best defense, the best defense itself.

    Each target is a bit above the previous one, so 3 stars always ask for more than 1.
    """
    two = min(100, max(goal + 5, round(0.9 * best_percent)))
    three = min(100, max(two + 5, best_percent))
    return [goal, two, three]


def stars(percent, goal, best_percent):
    """How many of the 3 targets the player reached."""
    return sum(percent >= t for t in targets(goal, best_percent))
