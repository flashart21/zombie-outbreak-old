"""Entry point, called by index.html once Python is running in the browser."""

import json

from js import window
from pyodide.ffi import create_proxy

from ui import page, style


def start():
    style.install()
    page.build()
    from ui import app        # imported after the page exists
    app.start()

    # Two small hooks used by the automated browser tests.
    def test_level(index):
        app.by_id("levels").classList.add("hidden")
        app.start_level(app.levels[index])

    window.zoTestLevel = create_proxy(test_level)
    window.zoTestSnap = create_proxy(lambda: json.dumps(app.game.snap))
