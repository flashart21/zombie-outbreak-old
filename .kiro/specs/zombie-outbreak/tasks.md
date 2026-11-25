# Implementation plan — ZombieOutbreak

- [x] 1. Project setup
  - Create the folder structure, `requirements.txt`, MIT `LICENSE`, empty `README.md`.
  - _Requirements: non-functional 1_

- [ ] 2. Campus data and loader
  - [x] 2.1 Write `data/campus.json` with the INPT-inspired buildings (21) and their paths.
  - [ ] 2.2 Implement `load_campus` in `zombie/campus.py`.
  - [ ] 2.3 Tests: valid file loads the right number of nodes and edges; invalid file raises `ValueError`.
  - _Requirements: 1.1, 1.3_

- [ ] 3. Simulation core
  - [ ] 3.1 Implement the `Simulation` dataclass and `new_simulation`.
  - [ ] 3.2 Implement `step`, `run_to_end` and `students_saved`.
  - [ ] 3.3 Unit tests on a small hand-made graph of 4 nodes.
  - [ ] 3.4 Property-based tests (hypothesis) for the 5 correctness properties in design.md.
  - _Requirements: 3.1 to 3.5, 7.1_

- [ ] 4. Random events
  - [ ] 4.1 Write `data/events.json`.
  - [ ] 4.2 Implement `draw_event` and connect it to `step`.
  - [ ] 4.3 Tests: with a fixed seed, the event is the same; a blocked path is really removed.
  - _Requirements: 4.1 to 4.3_

- [ ] 5. Strategy
  - [ ] 5.1 Implement `advice` with betweenness centrality.
  - [ ] 5.2 Implement `compare` for the 3 strategies.
  - [ ] 5.3 Tests: on a star graph, `advice` returns the centre; `compare` returns 3 strategies.
  - _Requirements: 5.1, 6.1, 6.2_

- [ ] 6. Streamlit interface
  - [ ] 6.1 Sidebar settings and validation.
  - [ ] 6.2 Draw the graph with Plotly, coloured by state.
  - [ ] 6.3 Buttons Next turn / Run to the end / Reset, with `st.session_state`.
  - [ ] 6.4 Event log and final score.
  - [ ] 6.5 Advice and Compare strategies (bar chart + curve).
  - _Requirements: 1.2, 2.1 to 2.4, 3.5, 5, 6, 7_

- [ ] 7. Spooky design
  - Dark theme, colours, short story intro, zombie emoji, clean layout.
  - _Requirements: Costume Contest category_

- [ ] 8. Submission
  - [ ] 8.1 README in English: what it is, how to run it, how Kiro was used.
  - [ ] 8.2 Deploy on Streamlit Community Cloud (free) to get a public URL.
  - [ ] 8.3 Demo video under 3 minutes, in English, on YouTube.
  - [ ] 8.4 Submit on Devpost before 4 December, 23:00 Morocco time.
