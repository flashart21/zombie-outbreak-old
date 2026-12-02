# 🧟 ZombieOutbreak

A zombie outbreak starts on a university campus. You can barricade three buildings. Choose wisely, and save as many students as you can.

**▶ Play it online: https://flashart21.github.io/zombie-outbreak/** (the first load takes a few seconds while Python starts in the browser)

Written in Python from top to bottom: the rules (`zombie/`) and the browser interface (`ui/`) both run in Python with Pyodide.

Built for the [Kiroween 2026](https://kiroween.devpost.com/) hackathon, **Costume Contest** category, with [Kiro](https://kiro.dev).

## The idea

A survival game on top of a real epidemic model. The campus (inspired by INPT, Rabat) is a graph: 21 buildings are nodes, 28 roads are edges.

It is **turn-based**: nothing moves until you press **Next hour** (or Space), so you have time to think. An optional *Auto play* plays one hour every 4 seconds.

**The story: "Nuit Blanche".** The night before the exams, the research lab secretly handed out a pill to study all night without sleeping. The students who took it did not wake up the same. Before each level you find a piece of evidence on campus (text messages, the night guard's logbook, a confidential email, the researcher's notebook, the antidote formula). Each one moves the story on **and** gives a hint for the level. Win the last level to read the final page. Found documents stay in the **Files** tab.

**A campaign of 5 levels** teaches the rules one at a time, each on its own part of the campus, and every night has a **scripted twist** halfway through, announced by the radio one hour before:

| Level | Map | New rule | Twist | Goal |
|---|---|---|---|---|
| 1. First Bite | Library wing (9 buildings), 5 h | Zombies bite their neighbours; a barricade stops them (click again in the same hour to undo) | A second outbreak far from the first | 60% |
| 2. Hold the Doors | Dorms and dining hall (10), 8 h | Zombies hammer barricades and can break them; click a barricade in a later hour to reinforce it | The panicking guard opens a door: one barricade is gone | 55% |
| 3. Patient Zero | Whole campus (21), 10 h | Patient zero is hidden; a bitten building glows orange for one hour; random events | Cover-up: the alarms are cut, bites stay hidden for 2 hours | 55% |
| 4. Nightmare | Whole campus (21), 12 h | Faster spread, fewer planks | Blackout: every barricade loses a point | 42% |
| 5. The Cure | Whole campus (21), 12 h | 2 medic kits heal an orange building before it turns | The horde hunts the Infirmary, where the kits are stored | 60% |

**The dawn debrief.** When the night ends, a chart compares your curve (students alive hour by hour) with *doing nothing* and with *the best defense the computer found* for the same patient zero: for 12 simulated nights it plays every strategy (biggest crowd first, crossroads first, with or without a spare plank) and keeps the best one each time. The debrief names the hours where you lost the most students, and a button replays a night played by the best strategy, its barricades flashing yellow.

**Stars are measured against that best defense:** 1 star for the goal, 2 stars near the best defense, 3 stars to beat it. A star unlocks the next level. Buildings next to a zombie get a red dashed outline. Bites travel along the roads, buildings shake when they turn, and the sounds and the background music (a dark drone and a creepy music box that speeds up as the campus falls) are generated live with the Web Audio API, with no audio files.

**The science panel** shows the buildings with the highest *betweenness centrality* (the ones most shortest paths go through) and runs 100 Monte Carlo outbreaks per quarantine strategy (no quarantine, 3 random buildings, 3 most central buildings).

Each level was tuned with simulated players over 300 nights. A careful bot wins level 1 every time, level 2 about 80% of the time, level 3 about 65% and level 4 about 30%. Level 5 was added later with Kiro (see below). A passive player almost never wins.

## Play it

The game is a static web page written in Python: the rules in `zombie/` and the whole interface in `ui/` run directly in the browser with [Pyodide](https://pyodide.org). `index.html` only shows a loading screen and starts Python. No server needed.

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
ui/app.py            draws the campus (SVG), animates each hour, handles clicks, debrief, story
ui/page.py           builds the page (panel, buttons, overlays) from Python
ui/sound.py          sounds and music, made live with the Web Audio API
ui/style.py          the haunted look (CSS rules injected by Python)
ui/dom.py            small helpers to talk to the browser from Python
data/levels.json     the 5 levels: buildings, rules, lesson, goal, twist, story document
zombie/campus.py     load the campus graph from data/campus.json
zombie/game.py       the night game: hidden infection, barricades, planks, dawn
zombie/simulation.py the base outbreak model used by the science panel
zombie/events.py     random events
zombie/strategy.py   centrality advice and Monte Carlo comparison
zombie/debrief.py    dawn debrief: best defense search, curves, key moments, stars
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
- **Tests.** 60 tests, including Hypothesis property tests for the star score and for the cure rule.
- The rest of the game code (graph model, turn engine, levels 1 to 4, science panel, SVG renderer, Web Audio, and the later twists, debrief and story) was written with another AI assistant and reviewed by us.

## License

MIT
