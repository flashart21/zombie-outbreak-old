"""State of one outbreak and the rules of one turn of spread."""

import random
from dataclasses import dataclass, field

import networkx as nx

HUMAN = "human"
ZOMBIE = "zombie"
QUARANTINE = "quarantine"


@dataclass
class Simulation:
    """Everything we need to know about one run of the outbreak."""

    graph: nx.Graph          # a private copy: events may remove paths from it
    p: float                 # probability that a zombie infects one neighbour
    rng: random.Random       # the only source of randomness (reproducible)
    state: dict              # building id -> HUMAN, ZOMBIE or QUARANTINE
    turn: int = 0
    over: bool = False
    history: list = field(default_factory=list)  # zombie buildings after each turn


def new_simulation(graph, start, p, quarantined=(), seed=0):
    """Create a run: everyone is human except patient zero and the quarantine."""
    if start in quarantined:
        raise ValueError("Patient zero cannot be in quarantine.")
    if not 0 <= p <= 1:
        raise ValueError("p must be between 0 and 1.")

    state = {node: HUMAN for node in graph}
    for node in quarantined:
        state[node] = QUARANTINE
    state[start] = ZOMBIE

    sim = Simulation(graph=graph.copy(), p=p, rng=random.Random(seed), state=state)
    sim.history.append(count_zombies(sim))
    sim.over = not can_spread(sim)
    return sim


def step(sim, boosted=None):
    """Play one turn and return the list of newly infected buildings.

    `boosted` is a building where the infection risk is doubled this turn.
    """
    if sim.over:
        return []

    # Collect the new zombies first, then apply them at the end of the turn:
    # a building infected this turn must not infect others in the same turn.
    new_zombies = set()
    for node, status in sim.state.items():
        if status != ZOMBIE:
            continue
        for neighbour in sim.graph.neighbors(node):
            if sim.state[neighbour] != HUMAN:
                continue
            risk = min(1.0, 2 * sim.p) if neighbour == boosted else sim.p
            if sim.rng.random() < risk:
                new_zombies.add(neighbour)

    for node in new_zombies:
        sim.state[node] = ZOMBIE

    sim.turn += 1
    sim.history.append(count_zombies(sim))
    sim.over = not can_spread(sim)
    return sorted(new_zombies)


def run_to_end(sim, max_turns=100):
    """Play turns until nothing can spread any more."""
    while not sim.over and sim.turn < max_turns:
        step(sim)
    sim.over = True
    return sim


def can_spread(sim):
    """True if at least one zombie still has a human neighbour."""
    for node, status in sim.state.items():
        if status == ZOMBIE:
            for neighbour in sim.graph.neighbors(node):
                if sim.state[neighbour] == HUMAN:
                    return True
    return False


def count_zombies(sim):
    """Number of zombie buildings."""
    return sum(1 for status in sim.state.values() if status == ZOMBIE)


def students_saved(sim):
    """Total number of students in buildings that are not zombies."""
    return sum(
        sim.graph.nodes[node]["students"]
        for node, status in sim.state.items()
        if status != ZOMBIE
    )
