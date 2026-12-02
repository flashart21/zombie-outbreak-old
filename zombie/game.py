"""The night game: survive until dawn.

Rules (one call to `play_hour` = one hour of the night):
- Patient zero is hidden. A newly bitten building is "infected" for one hour
  (it looks human) before it turns into a zombie building.
- Each hour, every zombie building tries to bite each healthy neighbour.
  The bigger the crowd inside the neighbour, the higher the risk.
- A barricade blocks the road, but zombies hammer it: each attack may cost it
  1 point of strength. At 0 the barricade breaks.
- The player spends planks to barricade a building (or to reinforce one).
  New planks arrive every 2 hours. Dawn comes after 12 hours.
"""

import random
from dataclasses import dataclass, field

import networkx as nx

HUMAN, INFECTED, ZOMBIE = "human", "infected", "zombie"

DIFFICULTY = {
    #             bite chance, barricade strength, planks at start, hours per new plank
    "easy":      {"p": 0.30, "strength": 4, "planks": 4, "plank_every": 2},
    "normal":    {"p": 0.45, "strength": 3, "planks": 3, "plank_every": 2},
    "nightmare": {"p": 0.55, "strength": 3, "planks": 2, "plank_every": 2},
}
DAWN = 12
BREAK_CHANCE = 0.5


@dataclass
class Night:
    graph: nx.Graph
    rng: random.Random
    rules: dict
    status: dict                                     # building -> HUMAN / INFECTED / ZOMBIE
    barricades: dict = field(default_factory=dict)   # building -> strength left
    planks: int = 0
    medkits: int = 0                                 # consumable cure items
    hour: int = 0
    over: bool = False
    patient_zero: str = ""
    this_hour: dict = field(default_factory=dict)     # building clicked this hour -> strength before (0 = none)
    dark_until: int = 0                              # cover-up twist: bites stay hidden until this hour
    hunted: str = ""                                 # hunt twist: the horde goes for this building


def new_night(graph, seed=0, difficulty="normal", patient_zero=None, rules=None):
    """Start a night. Everyone is human except patient zero.

    `rules` (used by the campaign levels) can override the difficulty:
    p, strength, planks, plank_every, plus optional
    hidden (patient zero starts hidden, default True), dawn (hours, default 12)
    and break_chance (default 0.5; 0 = unbreakable barricades).
    """
    rng = random.Random(seed)
    rules = {**DIFFICULTY[difficulty], **(rules or {})}
    start = patient_zero or rng.choice(sorted(graph))
    status = {node: HUMAN for node in graph}
    status[start] = INFECTED if rules.get("hidden", True) else ZOMBIE
    return Night(graph=graph.copy(), rng=rng, rules=rules, status=status,
                 planks=rules["planks"], medkits=rules.get("medkits", 0),
                 patient_zero=start)


def barricade(night, node):
    """Click on a building.

    - no barricade: spend one plank to barricade it;
    - barricaded during this hour: undo it and get the planks back (a misclick is free);
    - barricaded in an earlier hour: spend one plank to reinforce it.
    Returns a short message saying what happened.
    """
    if night.over:
        return "Dawn has come."
    if node in night.this_hour:
        before = night.this_hour.pop(node)
        night.planks += 1
        if before:
            night.barricades[node] = before
        else:
            night.barricades.pop(node, None)
        return "removed"
    if night.status[node] == ZOMBIE:
        return "Too late, zombies are inside."
    if node in night.barricades and night.rules.get("break_chance", BREAK_CHANCE) == 0:
        return "Already safe: in this level barricades never break."
    if night.planks <= 0:
        return "No planks left. Wait for the next delivery."
    night.planks -= 1
    night.this_hour[node] = night.barricades.get(node, 0)
    if node in night.barricades:
        night.barricades[node] += 1
        return "reinforced"
    night.barricades[node] = night.rules["strength"]
    return "barricaded"


def heal(night, node):
    """Cure an infected building, spending one medic kit. Returns a result string.

    Uses visible_status to decide eligibility — a building hidden as human (e.g.
    patient zero at hour 0) cannot be targeted, preventing the player from
    accidentally locating and curing a building they cannot see as infected.
    """
    if night.over:
        return "Dawn has come."
    if night.medkits == 0:
        return "No medic kits left."
    if night.status[node] == ZOMBIE:
        return "Too late, the building has turned."
    # Use what the player can actually see, not the raw status.
    if visible_status(night)[node] != INFECTED:
        return "This building is not infected."
    # node is visibly INFECTED
    night.status[node] = HUMAN
    night.medkits -= 1
    return "cured"


def bite_chance(night, target, boosted=None):
    """Bigger crowds are easier to bite: from 0.7 x p (empty) up to 1.5 x p (300 students)."""
    crowd = 0.7 + 0.8 * min(1.0, night.graph.nodes[target]["students"] / 300)
    chance = night.rules["p"] * crowd
    if target == boosted:
        chance *= 2
    if target == night.hunted:
        chance *= 2
    return min(0.95, chance)


def play_hour(night, boosted=None):
    """Play one hour. Returns what happened, for the interface to animate.

    {"turned": [...], "bites": [[from, to], ...], "attacks": [[from, to], ...],
     "broken": [...], "new_planks": int}
    """
    report = {"turned": [], "bites": [], "attacks": [], "broken": [], "new_planks": 0}
    if night.over:
        return report

    night.this_hour = {}

    # 1. Buildings bitten last hour turn into zombies.
    for node, status in night.status.items():
        if status == INFECTED:
            night.status[node] = ZOMBIE
            report["turned"].append(node)

    # 2. Zombies attack their neighbours. New bites are applied at the end of the hour.
    bitten = {}
    for node in sorted(night.status):
        if night.status[node] != ZOMBIE:
            continue
        for neighbour in sorted(night.graph.neighbors(node)):
            if night.status[neighbour] != HUMAN or neighbour in bitten:
                continue
            blocker = node if node in night.barricades else neighbour if neighbour in night.barricades else None
            if blocker:
                report["attacks"].append([node, neighbour])
                if night.rng.random() < night.rules.get("break_chance", BREAK_CHANCE):
                    night.barricades[blocker] -= 1
                    if night.barricades[blocker] <= 0:
                        del night.barricades[blocker]
                        report["broken"].append(blocker)
            elif night.rng.random() < bite_chance(night, neighbour, boosted):
                bitten[neighbour] = node

    for target, source in bitten.items():
        night.status[target] = INFECTED
        report["bites"].append([source, target])

    # The medic kits are stored in the hunted building: lose it, lose them.
    if night.hunted and night.status[night.hunted] == ZOMBIE and night.medkits:
        night.medkits = 0
        report["kits_lost"] = True

    # 3. The clock moves on, and sometimes planks arrive.
    night.hour += 1
    if night.hour % night.rules["plank_every"] == 0:
        night.planks += 1
        report["new_planks"] = 1

    if night.hour >= night.rules.get("dawn", DAWN) or not threat_left(night):
        finish(night)
    return report


def threat_left(night):
    """True while some zombie or infected building can still spread."""
    if any(s == INFECTED for s in night.status.values()):
        return True
    for node, status in night.status.items():
        if status == ZOMBIE:
            if any(night.status[n] == HUMAN for n in night.graph.neighbors(node)):
                return True
    return False


def finish(night):
    """End of the night: infected buildings are lost too."""
    night.over = True
    for node, status in night.status.items():
        if status == INFECTED:
            night.status[node] = ZOMBIE


def saved(night):
    """Students in buildings that are still human."""
    return sum(night.graph.nodes[n]["students"] for n, s in night.status.items() if s == HUMAN)


def visible_status(night):
    """What the player sees. Patient zero stays hidden until it turns."""
    def hidden(n, s):
        if s != INFECTED:
            return False
        return night.hour < night.dark_until or (n == night.patient_zero and night.hour == 0)
    return {n: (HUMAN if hidden(n, s) else s) for n, s in night.status.items()}


def random_event(night, events, chance=0.25):
    """Maybe trigger a random event before the hour is played.

    Returns (message, boosted_building). "crowded" doubles the bite risk of
    one human building this hour; "block_path" removes a road for good.
    """
    if night.over or not events or night.rng.random() >= chance:
        return None, None
    event = night.rng.choice(events)
    names = night.graph.nodes
    if event["type"] == "crowded":
        humans = sorted(n for n, s in night.status.items() if s == HUMAN)
        if humans:
            node = night.rng.choice(humans)
            return event["text"].format(node=names[node]["name"]), node
    if event["type"] == "block_path":
        edges = sorted(night.graph.edges)
        if edges:
            a, b = night.rng.choice(edges)
            night.graph.remove_edge(a, b)
            return event["text"].format(a=names[a]["name"], b=names[b]["name"]), None
    return None, None


def apply_twist(night, twist):
    """The scripted surprise of a level, played once at `twist["hour"]`.

    Types:
    - "outbreak": a second building, away from the zombies, is bitten;
    - "open_door": someone removes one of the player's barricades;
    - "cover_up": for `length` hours, bitten buildings are not shown;
    - "blackout": every barricade loses 1 point of strength;
    - "hunt": the horde goes for `node` (double bite risk until dawn).
    Returns {"type", "text", "nodes"} so the page can show it.
    """
    kind, names = twist["type"], night.graph.nodes
    touched = []
    if kind == "outbreak":
        danger = {n for n, s in night.status.items() if s != HUMAN}
        near = danger | {m for n in danger for m in night.graph.neighbors(n)}
        options = sorted(n for n, s in night.status.items()
                         if s == HUMAN and n not in near and n not in night.barricades)
        if options:
            node = night.rng.choice(options)
            night.status[node] = INFECTED
            touched = [node]
    elif kind == "open_door":
        if night.barricades:
            node = night.rng.choice(sorted(night.barricades))
            del night.barricades[node]
            touched = [node]
    elif kind == "cover_up":
        night.dark_until = night.hour + twist.get("length", 2)
    elif kind == "blackout":
        for node in sorted(night.barricades):
            night.barricades[node] -= 1
            if night.barricades[node] <= 0:
                del night.barricades[node]
                touched.append(node)
    elif kind == "hunt":
        night.hunted = twist["node"]
        touched = [twist["node"]]
    where = ", ".join(names[n]["name"] for n in touched) or "nowhere"
    return {"type": kind, "text": twist["text"].format(node=where), "nodes": touched}


def play_turn(night, level, events=()):
    """One full hour of a campaign level: random event, the hour, then the twist.

    Shared by the browser and the debrief simulations so both play the same rules.
    Returns (report, event_message, twist_or_None, warning_or_None).
    """
    message, boosted = random_event(night, events) if level.get("events") else (None, None)
    report = play_hour(night, boosted)
    report["crowded"] = boosted
    twist, warning = None, None
    plot = level.get("twist")
    if plot and not night.over:
        if night.hour == plot["hour"]:
            twist = apply_twist(night, plot)
        elif night.hour == plot["hour"] - 1:
            warning = plot.get("warning")
    return report, message, twist, warning


def stars(percent_saved, goal):
    """Return 0–3 stars based on how far above the level goal the player scored.

    Thresholds:
      - 0 stars: percent_saved < goal
      - 1 star:  goal       <= percent_saved < goal + 15
      - 2 stars: goal + 15  <= percent_saved < goal + 30
      - 3 stars: percent_saved >= goal + 30
    """
    if percent_saved >= goal + 30:
        return 3
    if percent_saved >= goal + 15:
        return 2
    if percent_saved >= goal:
        return 1
    return 0
