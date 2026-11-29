# 🧟 ZombieOutbreak

A zombie outbreak starts on a university campus. You can barricade three buildings. Choose wisely, and save as many students as you can.

Built for the [Kiroween 2026](https://kiroween.devpost.com/) hackathon, **Costume Contest** category, with [Kiro](https://kiro.dev).

## The idea

A survival game on top of a real epidemic model. The campus (inspired by INPT, Rabat) is a graph: 21 buildings are nodes, 28 roads are edges.

- **Patient zero is hidden.** A bitten building looks orange for one hour, then turns into a zombie building.
- **Each hour**, every zombie building tries to bite its healthy neighbours. Bigger crowds are bitten faster.
- **Click a building to barricade it** (1 plank), click again to reinforce it. Zombies hammer barricades and weak ones break.
- **Planks are scarce**: a few at the start, then one more every 2 or 3 hours. Survive 12 hours until dawn.
- Bites travel along the roads, buildings shake when they turn, and the sounds (growls, hammering, heartbeat, radio) are generated live with the Web Audio API.

**The science panel** shows the buildings with the highest *betweenness centrality* (the ones most shortest paths go through) and runs 100 Monte Carlo outbreaks per quarantine strategy (no quarantine, 3 random buildings, 3 most central buildings).

The difficulty was tuned with simulated players over 300 nights each (Normal: a passive player saves about 3% of the students, a careful one about 65%).

## Play it

The game is a static web page: the Python rules in `zombie/` run directly in the browser with [Pyodide](https://pyodide.org). No server needed.

```bash
python3 -m http.server 8000     # then open http://localhost:8000
```

Run the tests:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

## Project structure

```
index.html           the game page
web/game.js          draws the campus (SVG) and handles clicks
web/style.css        the haunted look
zombie/campus.py     load the campus graph from data/campus.json
zombie/game.py       the night game: hidden infection, barricades, planks, dawn
zombie/simulation.py the base outbreak model used by the science panel
zombie/events.py     random events
zombie/strategy.py   centrality advice and Monte Carlo comparison
zombie/web_api.py    JSON bridge between the page and the Python code
tests/               unit tests + property-based tests (hypothesis)
.kiro/               spec (requirements, design, tasks) and steering rules
```

## How we used Kiro

_To be written by the team: spec-driven development (`.kiro/specs/`), steering rules (`.kiro/steering/`), hooks, and what we learned._

## License

MIT
