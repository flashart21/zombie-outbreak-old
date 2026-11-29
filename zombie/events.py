"""Random events that shake up the outbreak."""

import json


def load_events(path):
    """Read the list of possible events from a JSON file."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def draw_event(sim, events, chance=0.3):
    """Maybe draw one event and apply it to the simulation.

    Returns (message, boosted_building). Both are None if nothing happens.
    - "crowded": a human building gets a doubled infection risk this turn.
    - "block_path": a random path is removed for the rest of the run.
    """
    if not events or sim.rng.random() >= chance:
        return None, None

    event = sim.rng.choice(events)
    names = sim.graph.nodes

    if event["type"] == "crowded":
        humans = sorted(n for n, s in sim.state.items() if s == "human")
        if not humans:
            return None, None
        node = sim.rng.choice(humans)
        return event["text"].format(node=names[node]["name"]), node

    if event["type"] == "block_path":
        edges = sorted(sim.graph.edges)
        if not edges:
            return None, None
        a, b = sim.rng.choice(edges)
        sim.graph.remove_edge(a, b)
        text = event["text"].format(a=names[a]["name"], b=names[b]["name"])
        return text, None

    return None, None
