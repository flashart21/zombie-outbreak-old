# Design — ZombieOutbreak

## Overview

Four small Python modules hold all the logic. The Streamlit app only reads user input, calls these modules and draws the result.

```
zombie-outbreak/
├── app.py              # Streamlit interface (UI only)
├── zombie/
│   ├── campus.py       # load the graph from JSON
│   ├── simulation.py   # state of one run + one turn of spread
│   ├── events.py       # random events
│   └── strategy.py     # centrality advice + strategy comparison
├── data/
│   ├── campus.json
│   └── events.json
├── tests/
│   ├── test_campus.py
│   ├── test_simulation.py
│   ├── test_events.py
│   └── test_strategy.py
├── requirements.txt    # streamlit, networkx, plotly, pytest, hypothesis
├── LICENSE             # MIT
└── README.md
```

## Data

`data/campus.json`
```json
{
  "nodes": [
    {"id": "cafeteria", "name": "Cafétéria", "students": 100, "x": 500, "y": 280, "zone": "vie"},
    {"id": "salles_cours", "name": "Bloc des salles de cours", "students": 180, "x": 300, "y": 320, "zone": "academique"}
  ],
  "edges": [["cafeteria", "salles_cours"]]
}
```
The campus has 21 buildings in 5 zones (entree, academique, vie, residences, sport). `x` and `y` are fixed map positions (use them instead of `spring_layout`), `zone` can drive colours or labels. The file already exists in `data/campus.json`.

`data/events.json`
```json
[
  {"type": "crowded", "text": "The {node} is crowded! Infection doubled there this turn."},
  {"type": "block_path", "text": "The path {a} – {b} is blocked."}
]
```

## Modules

### campus.py
- `load_campus(path) -> nx.Graph`: reads the JSON, adds each node with its `name` and `students` attributes, adds the edges. Raises `ValueError` with a clear message if the file is invalid.

### simulation.py
States are strings: `"human"`, `"zombie"`, `"quarantine"`.

```python
@dataclass
class Simulation:
    graph: nx.Graph
    p: float
    rng: random.Random
    state: dict[str, str]     # node id -> state
    turn: int = 0
    history: list[int]        # number of zombie buildings after each turn
    over: bool = False
```

- `new_simulation(graph, start, p, quarantined, seed) -> Simulation`: every node is human, the quarantined ones are quarantine, `start` is zombie.
- `step(sim, boost=None) -> list[str]`: one turn. For each zombie node, for each human neighbour, draw `rng.random() < p` (or `2p` capped at 1 if the neighbour is the boosted node). New zombies are collected first and applied at the end of the turn, so that a building infected this turn does not infect others in the same turn. Returns the list of newly infected nodes. Sets `over = True` if no human neighbour of a zombie is left.
- `run_to_end(sim, max_turns=100)`: calls `step` until `over`.
- `students_saved(sim) -> int`: sum of students in non-zombie buildings.

### events.py
- `draw_event(sim, events, chance=0.3) -> dict | None`: with probability `chance`, picks an event and applies it. `crowded` returns the boosted node for this turn. `block_path` removes a random edge from the graph copy used by this run.

### strategy.py
- `advice(graph, k=3) -> list[str]`: the k nodes with the highest `nx.betweenness_centrality`.
- `compare(graph, start, p, runs=100, seed=0) -> dict`: for each strategy (`none`, `random`, `centrality`), runs `runs` simulations and returns the average students saved and the average zombie curve.

## Interface (app.py)

- Sidebar: patient zero, p, seed, quarantined buildings (multiselect, max 3).
- Main area: graph drawn with Plotly (node positions from the `x` and `y` fields of campus.json), buttons "Next turn", "Run to the end", "Reset", "Advice", "Compare strategies", event log, final score.
- The `Simulation` object is kept in `st.session_state` between clicks.
- Spooky theme: dark background (`.streamlit/config.toml`), red and green colours, a short story text at the top, zombie emoji on infected buildings.

## Correctness properties (tested with hypothesis)

1. A quarantined building never becomes a zombie.
2. The number of zombie buildings never decreases from one turn to the next.
3. With p = 0, nothing spreads beyond patient zero.
4. With p = 1 and no quarantine, every building connected to patient zero becomes a zombie.
5. The same seed always gives the same run.

## Error handling

- Invalid JSON or unknown node in an edge: `ValueError`, shown with `st.error` in the app.
- More than 3 quarantined buildings, or patient zero in quarantine: the app refuses and shows a warning.
