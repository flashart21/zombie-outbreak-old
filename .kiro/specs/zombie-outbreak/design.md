# Design — ZombieOutbreak

## Overview

Four small Python modules hold all the logic. The interface is a browser game (`index.html`, `web/`) that runs these same Python modules with Pyodide, through the small bridge `zombie/web_api.py`. JavaScript only draws the map and handles clicks.

```
zombie-outbreak/
├── index.html          # the game page
├── web/                # style.css, game.js (drawing + clicks), vendor/networkx wheel
├── zombie/
│   ├── campus.py       # load the graph from JSON
│   ├── simulation.py   # state of one run + one turn of spread
│   ├── events.py       # random events
│   ├── strategy.py     # centrality advice + strategy comparison
│   └── web_api.py      # JSON bridge used by the browser
├── data/
│   ├── campus.json
│   └── events.json
├── tests/
│   ├── test_campus.py
│   ├── test_simulation.py
│   ├── test_events.py
│   └── test_strategy.py
├── requirements.txt    # networkx, pytest, hypothesis (tests only)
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

## Interface (browser game)

- Night game rules live in `zombie/game.py`: hidden patient zero, one hour of incubation (orange), bite chance growing with the crowd, barricades with strength that zombies hammer down, limited planks (+1 every 2 or 3 hours), dawn after 6 to 12 hours depending on the level. The game is turn-based (the player presses "Next hour"). A campaign of 4 levels in `data/levels.json` sets the buildings, rules (bite chance, strength, planks, hours, hidden start, unbreakable barricades, events), lesson and goal of each level. A second click on a building in the same hour undoes the barricade and gives the plank back.
- A night scene drawn in SVG: moon that sets as dawn comes, fog, bats, dead trees, roads, and each building as a small house sized by its students.
- Animations: bites travel along roads, buildings shake when they turn, barricades jolt when hit and planks fall when they break. Sounds are generated with the Web Audio API (no audio files).
- The clock moves one hour every 2.6 s; the player can pause (space bar) and click buildings at any time.
- The science panel: centrality advice and the Monte Carlo comparison from `zombie/strategy.py`.
- Hosting: static files on GitHub Pages, no server.

## Correctness properties (tested with hypothesis)

1. A quarantined building never becomes a zombie.
2. The number of zombie buildings never decreases from one turn to the next.
3. With p = 0, nothing spreads beyond patient zero.
4. With p = 1 and no quarantine, every building connected to patient zero becomes a zombie.
5. The same seed always gives the same run.

## Error handling

- Invalid JSON or unknown node in an edge: `ValueError`, shown with `st.error` in the app.
- More than 3 quarantined buildings, or patient zero in quarantine: the app refuses and shows a warning.
