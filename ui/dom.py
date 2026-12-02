"""Small helpers to build and change the web page from Python (run by Pyodide).

The `js` module gives Python direct access to the browser: `document`, `window`...
Python functions passed to the browser (clicks, timers) must be wrapped in a proxy.
"""

import json
import re

from js import Object, document, window
from pyodide.ffi import create_once_callable, create_proxy, to_js

SVG = "http://www.w3.org/2000/svg"
_keep = []        # proxies that must live as long as the page (event handlers)


def by_id(name):
    """The element with this id."""
    return document.getElementById(name)


def js_obj(value):
    """Convert Python dicts and lists into plain JavaScript objects and arrays."""
    return to_js(value, dict_converter=Object.fromEntries)


def svg(tag, attrs=None, parent=None, text=None):
    """Create an SVG element, set its attributes, and add it to `parent`."""
    node = document.createElementNS(SVG, tag)
    for key, value in (attrs or {}).items():
        node.setAttribute(key, str(value))
    if text is not None:
        node.textContent = text
    if parent is not None:
        parent.appendChild(node)
    return node


def parse_spec(spec):
    """ "button#btn-next.primary.big" -> ("button", "btn-next", ["primary", "big"])."""
    match = re.fullmatch(r"([a-z0-9]*)(?:#([\w-]+))?((?:\.[\w-]+)*)", spec)
    tag, ident, classes = match.groups()
    return tag or "div", ident or "", [c for c in classes.split(".") if c]


def h(spec, attrs=None, *children, text=None):
    """Create an HTML element from a short spec like "button#btn-next.primary.big".

    `children` can be elements or strings; `attrs` sets attributes (data-*, title...).
    """
    tag, ident, classes = parse_spec(spec)
    node = document.createElement(tag or "div")
    if ident:
        node.id = ident
    if classes:
        node.className = " ".join(classes)
    for key, value in (attrs or {}).items():
        node.setAttribute(key, str(value))
    if text is not None:
        node.textContent = text
    for child in children:
        if child is None:
            continue
        node.appendChild(document.createTextNode(child) if isinstance(child, str) else child)
    return node


def on(node, event, handler, options=None):
    """Call `handler(event)` when `event` happens on `node`. Returns the proxy."""
    proxy = create_proxy(handler)
    _keep.append(proxy)
    if options:
        node.addEventListener(event, proxy, js_obj(options))
    else:
        node.addEventListener(event, proxy)
    return proxy


def click(name, handler):
    """Run `handler()` when the element with this id is clicked."""
    on(by_id(name), "click", lambda event: handler())


def later(ms, handler):
    """Run `handler()` once, after `ms` milliseconds. Returns the timer id."""
    return window.setTimeout(create_once_callable(handler), ms)


def cancel(timer):
    """Cancel a timer started with `later`."""
    if timer is not None:
        window.clearTimeout(timer)


def every(ms, handler):
    """Run `handler()` every `ms` milliseconds. Returns the interval id."""
    proxy = create_proxy(handler)
    _keep.append(proxy)
    return window.setInterval(proxy, ms)


def stop(interval):
    if interval is not None:
        window.clearInterval(interval)


def next_frame(handler):
    """Run `handler(time)` at the next animation frame."""
    window.requestAnimationFrame(create_once_callable(handler))


def restart_class(node, name):
    """Remove then add a CSS class, so its animation plays again from the start."""
    node.classList.remove(name)
    node.getBoundingClientRect()          # forces the browser to notice the removal
    node.classList.add(name)


def storage_get(key, default):
    """Read a JSON value from the browser storage (private mode: default)."""
    try:
        raw = window.localStorage.getItem(key)
        return json.loads(raw) if raw else default
    except Exception:
        return default


def storage_set(key, value):
    try:
        window.localStorage.setItem(key, json.dumps(value) if not isinstance(value, str) else value)
    except Exception:
        pass                              # no storage: nothing is remembered
