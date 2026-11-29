# 🧟 ZombieOutbreak

A zombie outbreak starts on a university campus. You can barricade three buildings. Choose wisely, and save as many students as you can.

**▶ Play it online: https://flashart21.github.io/zombie-outbreak/** (the first load takes a few seconds while Python starts in the browser)

Built for the [Kiroween 2026](https://kiroween.devpost.com/) hackathon, **Costume Contest** category, with [Kiro](https://kiro.dev).

## The idea

A survival game on top of a real epidemic model. The campus (inspired by INPT, Rabat) is a graph: 21 buildings are nodes, 28 roads are edges.

It is **turn-based**: nothing moves until you press **Next hour** (or Space), so you have time to think. An optional *Auto play* plays one hour every 4 seconds.

**A campaign of 5 levels** teaches the rules one at a time, each on its own part of the campus:

| Level | Map | New rule | Goal |
|---|---|---|---|
| 1. First Bite | Library wing (9 buildings) | Zombies bite their neighbours; a barricade stops them (click again in the same hour to undo) | 60% |
| 2. Hold the Doors | Dorms and dining hall (10) | Zombies hammer barricades and can break them; click a barricade in a later hour to reinforce it | 55% |
| 3. Patient Zero | Whole campus (21) | Patient zero is hidden; a bitten building glows orange for one hour, random events | 50% |
| 4. Nightmare | Whole campus (21) | Faster spread, fewer planks, 12 hours | 40% |
| 5. The Cure | Whole campus (21) | 2 medic kits: heal an orange (bitten) building before it turns; stronger barricades | 45% |

Reach the goal for 1 star, goal +15 for 2 stars, goal +30 for 3 stars. A star unlocks the next level. Buildings next to a zombie get a red dashed outline, so you always know where the danger is. Bites travel along the roads, buildings shake when they turn, and the sounds and the background music (a dark drone and a creepy music box that speeds up as the campus falls) are generated live with the Web Audio API, with no audio files.

**The science panel** shows the buildings with the highest *betweenness centrality* (the ones most shortest paths go through) and runs 100 Monte Carlo outbreaks per quarantine strategy (no quarantine, 3 random buildings, 3 most central buildings).

Each level was tuned with simulated players over 300 nights. A careful bot wins level 1 every time, level 2 about 80% of the time, level 3 about 65% and level 4 about 30%. Level 5 was added later with Kiro (see below). A passive player almost never wins.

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
web/game.js          draws the campus (SVG), the levels and handles clicks
web/style.css        the haunted look
data/levels.json     the 5 levels: buildings, rules, lesson, goal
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

- **Spec first.** We wrote the main spec in `.kiro/specs/zombie-outbreak/` (requirements, a design with correctness properties, tasks) and kept it in sync as the game moved from a Streamlit dashboard to a turn-based browser game.
- **A whole level built by Kiro from a spec.** Kiro's Spec agent generated `.kiro/specs/level-5-the-cure/` from a one-paragraph idea: requirements, a design with correctness properties, and tasks grouped in dependency waves. Kiro then ran the tasks with *Run all tasks*: the `heal` rule and medic kits in `zombie/game.py`, the bridge in `zombie/web_api.py`, the button, counter and sound in the page, the level in `data/levels.json`, and the tests.
- **Bug Fix agent.** Our browser test of level 5 found two bugs (a crash after a cure, and a medic kit that could reveal a hidden patient zero). Kiro's Bug Fix agent found the causes, fixed both and added a regression test.
- **Spec tasks on the main spec.** Kiro implemented tasks 10.1 and 10.2: the star score as a Python function with a Hypothesis property test, then its wiring into the page.
- **Steering.** `.kiro/steering/project.md` keeps the code simple (Python 3.11+, no extra dependencies, short functions with docstrings, a test for every new function). `.kiro/steering/game-design.md`, written with Kiro, sets the rules for levels: easy to pick up but hard to win, one new mechanic per level with a one-line lesson, game logic in Python with tests, and a visible sign, a Guide line and a radio message for every mechanic.
- **Two hooks** in `.kiro/hooks/`: one runs `pytest` whenever a Python file in `zombie/` or `tests/` is saved; the other checks `data/levels.json` whenever it is saved.
- **Tests.** 48 tests, including Hypothesis property tests for the star score and for the cure rule.
- The earlier game code (graph model, turn engine, levels 1 to 4, science panel, SVG renderer, Web Audio) was written with another AI assistant and reviewed by us.

## License

MIT
