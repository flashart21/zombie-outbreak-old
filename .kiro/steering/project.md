# Project steering

- Language: Python 3.11+. Libraries allowed: streamlit, networkx, plotly, pytest, hypothesis. Do not add other dependencies without asking.
- Keep the code simple and readable for second-year engineering students: short functions (about 30 lines max), clear names, a docstring on every function, comments on any non-obvious line.
- All simulation logic lives in `zombie/`. `app.py` only handles the interface.
- Every new function gets a test in `tests/`. Run `pytest` after each task.
- Always use the `random.Random` object stored in the simulation (never the global `random`), so that runs are reproducible with a seed.
- Code, comments and README in English.
