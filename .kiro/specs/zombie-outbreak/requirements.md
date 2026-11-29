# Requirements — ZombieOutbreak

## Introduction

ZombieOutbreak is a small simulation game. A zombie outbreak starts on a university campus (INPT, Rabat). The campus is a graph: buildings are nodes and paths are edges. Each turn, zombies may infect neighbouring buildings with a given probability. The player chooses which buildings to quarantine and tries to save as many students as possible. The app also recommends the most strategic buildings to close and compares quarantine strategies.

The game rules are written in Python and run in the browser with Pyodide, inside a game page with a dark, spooky interface (Kiroween category: Costume Contest).

## Requirement 1 — Campus map

**User story:** As a player, I want to see the campus as a map of buildings and paths, so that I understand where the infection can spread.

1. WHEN the app starts THEN the system SHALL load the campus graph from `data/campus.json` (nodes with a name and a number of students, edges between nodes).
2. The system SHALL draw the graph with each building coloured by its state: green = human, red = zombie, grey = quarantined.
3. IF `campus.json` is missing or invalid THEN the system SHALL show a clear error message instead of crashing.

## Requirement 2 — Simulation settings

**User story:** As a player, I want to choose how the outbreak starts, so that I can test different scenarios.

1. The system SHALL let the player choose the starting building (patient zero).
2. The system SHALL let the player choose the infection probability p, between 0.05 and 0.9.
3. The system SHALL let the player choose a random seed, so that a run can be repeated exactly.
4. The system SHALL let the player select up to 3 buildings to quarantine before the simulation starts.

## Requirement 3 — Infection spread

**User story:** As a player, I want the infection to spread turn by turn, so that I can watch the outbreak evolve.

1. WHEN the player clicks "Next turn" THEN for each zombie building, the system SHALL try to infect each non-quarantined human neighbour with probability p.
2. A quarantined building SHALL never become a zombie and SHALL never pass the infection on.
3. A zombie building SHALL stay a zombie until the end of the run.
4. WHEN no new building can be infected THEN the system SHALL end the run and show "Outbreak over".
5. The system SHALL let the player run the whole simulation at once ("Run to the end").

## Requirement 4 — Random events

**User story:** As a player, I want random events to happen, so that each game feels different.

1. At each turn, the system SHALL draw at most one event from a list in `data/events.json`, with a given probability.
2. Events SHALL include at least: "Crowded cafeteria" (infection probability doubled for one building this turn) and "Path blocked" (one edge removed for the rest of the run).
3. The system SHALL show the event of the turn in a log.

## Requirement 5 — Strategy advice

**User story:** As a player, I want the app to tell me which buildings are the most important to close, so that I learn a good strategy.

1. WHEN the player clicks "Advice" THEN the system SHALL compute the betweenness centrality of every building and show the 3 highest.
2. The system SHALL explain in one sentence why these buildings matter (many shortest paths go through them).

## Requirement 6 — Strategy comparison

**User story:** As a player, I want to compare strategies, so that I can see which one saves the most students.

1. WHEN the player clicks "Compare strategies" THEN the system SHALL run 100 simulations for each strategy: no quarantine, 3 random buildings, 3 buildings with the highest centrality.
2. The system SHALL show the average number of students saved for each strategy.
3. The system SHALL show a chart of the number of zombie buildings per turn (average curve per strategy).

## Requirement 7 — Score

1. At the end of a run, the system SHALL show the number of students saved and the number of turns.

## Non-functional requirements

1. The simulation logic SHALL be in plain Python modules, separate from the interface, so that it can be tested without the interface.
2. Every module SHALL have unit tests (pytest), and the core rules SHALL have property-based tests (hypothesis).
3. A run of 100 simulations on the campus graph SHALL take less than 5 seconds.
4. The code SHALL stay simple: no function longer than about 30 lines, with docstrings and comments.

## Requirement 8 — Campaign

**User story:** As a player, I want to learn the rules one at a time and then face harder nights, so that the game is easy to play but hard to win.

1. The game SHALL be turn-based: an hour is played only when the player presses "Next hour" (or Space). An optional auto play MAY play one hour every few seconds.
2. The levels SHALL be described in `data/levels.json` (buildings, rules, lesson, goal), so that a new level needs no code change.
3. Each level SHALL show a one-sentence lesson before it starts, and play only on its own buildings.
4. WHEN a night ends THEN the system SHALL show 0 to 3 stars (goal, goal +15, goal +30). A level SHALL unlock when the previous one has at least 1 star.
5. Buildings next to a zombie SHALL be highlighted, so the player always sees the danger.

## Requirement 9 — Score in Python

**User story:** As a developer, I want the star score to be a tested Python function, so that the rules stay in `zombie/`.

1. `stars(percent_saved, goal)` SHALL return 0, 1, 2 or 3, and SHALL never decrease when the percentage grows.
2. The browser API SHALL send the stars of a finished night, and the page SHALL use them instead of its own JavaScript copy.
