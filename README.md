# 🧟 ZombieOutbreak

A zombie outbreak starts on a university campus. You can barricade three buildings. Choose wisely, and save as many students as you can.

Built for the [Kiroween 2026](https://kiroween.devpost.com/) hackathon, **Costume Contest** category, with [Kiro](https://kiro.dev).

## The idea

Behind the costume, ZombieOutbreak is a real epidemic model. The campus (inspired by INPT, Rabat) is a graph: 21 buildings are nodes, 28 paths are edges. Each turn, every zombie building infects each healthy neighbour with probability `p`. Without barricades the whole campus always falls; barricades decide how many students survive.

- **Barricade by clicking**: patient zero is revealed, you click up to 3 buildings to board them up, pick a difficulty and start the night.
- **Watch it spread** hour by hour, with random events (lunch rush, blocked paths) reported in a survivors' radio log, and a rank at dawn.
- **Advice**: the app recommends the 3 buildings with the highest *betweenness centrality*, the ones most shortest paths go through.
- **Compare strategies**: 100 Monte Carlo outbreaks for each strategy (no quarantine, 3 random buildings, 3 most central buildings), with the average students saved and the average zombie curve.

The same model is used to study real epidemics and the spread of misinformation on social networks.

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
zombie/simulation.py state of one outbreak and one turn of spread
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
