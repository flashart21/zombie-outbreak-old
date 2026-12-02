# Project steering

- Language: Python 3.11+. Python libraries allowed: networkx, pytest, hypothesis. The interface is written in Python too, in `ui/`, and runs in the browser with Pyodide (it uses the `js` module to draw the page); `index.html` only starts Python. Do not add other dependencies without asking.
- Keep the code simple and readable for second-year engineering students: short functions (about 30 lines max), clear names, a docstring on every function, comments on any non-obvious line.
- All game rules live in Python in `zombie/`. `ui/app.py` only draws and handles clicks, and talks to Python through `zombie/web_api.py`.
- Every new function gets a test in `tests/`. Run `pytest` after each task.
- Always use the `random.Random` object stored in the simulation (never the global `random`), so that runs are reproducible with a seed.
- Code, comments and README in English.
