# Implementation plan — ZombieOutbreak

- [x] 1. Project setup
  - Create the folder structure, `requirements.txt`, MIT `LICENSE`, empty `README.md`.
  - _Requirements: non-functional 1_

- [x] 2. Campus data and loader
  - [x] 2.1 Write `data/campus.json` with the INPT-inspired buildings (21) and their paths.
  - [x] 2.2 Implement `load_campus` in `zombie/campus.py`.
  - [x] 2.3 Tests: valid file loads the right number of nodes and edges; invalid file raises `ValueError`.
  - _Requirements: 1.1, 1.3_

- [x] 3. Simulation core
  - [x] 3.1 Implement the `Simulation` dataclass and `new_simulation`.
  - [x] 3.2 Implement `step`, `run_to_end` and `students_saved`.
  - [x] 3.3 Unit tests on a small hand-made graph of 4 nodes.
  - [x] 3.4 Property-based tests (hypothesis) for the 5 correctness properties in design.md.
  - _Requirements: 3.1 to 3.5, 7.1_

- [x] 4. Random events
  - [x] 4.1 Write `data/events.json`.
  - [x] 4.2 Implement `draw_event` and connect it to `step`.
  - [x] 4.3 Tests: with a fixed seed, the event is the same; a blocked path is really removed.
  - _Requirements: 4.1 to 4.3_

- [x] 5. Strategy
  - [x] 5.1 Implement `advice` with betweenness centrality.
  - [x] 5.2 Implement `compare` for the 3 strategies.
  - [x] 5.3 Tests: on a star graph, `advice` returns the centre; `compare` returns 3 strategies.
  - _Requirements: 5.1, 6.1, 6.2_

- [x] 6. Interface (first Streamlit, then replaced by the browser game in index.html + web/)
  - [x] 6.1 Sidebar settings and validation.
  - [x] 6.2 Draw the graph with Plotly, coloured by state.
  - [x] 6.3 Buttons Next turn / Run to the end / Reset, with `st.session_state`.
  - [x] 6.4 Event log and final score.
  - [x] 6.5 Advice and Compare strategies (bar chart + curve).
  - _Requirements: 1.2, 2.1 to 2.4, 3.5, 5, 6, 7_

- [x] 7. Spooky design
  - Dark theme, colours, short story intro, zombie emoji, clean layout.
  - _Requirements: Costume Contest category_

- [ ] 8. Submission
  - [ ] 8.1 README in English: what it is, how to run it, how Kiro was used.
  - [ ] 8.2 Deploy on GitHub Pages (free) to get a public URL.
  - [ ] 8.3 Demo video under 3 minutes, in English, on YouTube.
  - [ ] 8.4 Submit on Devpost before 4 December, 22:00 Morocco time (14:00 PT).

- [x] 9. Campaign (turn-based play, 4 levels in data/levels.json, lessons, stars, danger highlight)
  - _Requirements: 8.1 to 8.5_

- [x] 10. Score in Python
  - [x] 10.1 Add `stars(percent_saved, goal)` in `zombie/game.py` with unit tests and a hypothesis test (never decreases).
  - [x] 10.2 Add `"stars"` to the snapshot in `zombie/web_api.py` when the night is over, and use it in `finish()` in `web/game.js` instead of `starsFor`.
  - _Requirements: 9.1, 9.2_
