"""ZombieOutbreak: the browser game, written in Python and run by Pyodide.

The rules live in `zombie/` (game.py, debrief.py...). This module draws the
campus, animates what the rules report, and handles the player's clicks.
"""

import json
import math
import random

from js import document, performance, window

from ui import dom
from ui.dom import by_id, later, svg
from ui.sound import music, sound
from zombie import web_api as api

OFFSET = (40, 50)              # shift campus.json coordinates into the map
AUTO_MS = 4000                 # one hour in "Auto play" mode
BITE_MS = 900                  # how long a bite takes to travel along a road
SAVE_KEY = "zombieoutbreak-stars"
NOTES_KEY = "zombieoutbreak-notes"
PANEL_KEY = "zombieoutbreak-panel"
STRATEGY_COLORS = ["#d0101e", "#8d8d8d", "#8ee59e"]
TWIST_TITLES = {"outbreak": "Second outbreak", "open_door": "A door opens", "cover_up": "Cover-up",
                "blackout": "Blackout", "hunt": "The hunt"}


class Game:
    """Everything the page needs to remember between two clicks."""

    def __init__(self):
        self.phase = "loading"      # night / over / replay
        self.level = None
        self.snap = None            # the last snapshot sent by the Python rules
        self.hidden = set()         # buildings bitten this hour, not shown yet
        self.timer = None           # auto play
        self.busy = False           # an hour is being animated
        self.armed = False          # medic kit selected
        self.report_open = False
        self.advice = set()         # replay: barricades just placed by the best strategy
        self.debrief = None
        self.replay_timer = None
        self.toast_timer = None
        self.twist_timer = None


game = Game()
campus = json.loads(api.campus())
nodes = {n["id"]: n for n in campus["nodes"]}
levels = json.loads(api.levels())
by_building = {}                # id -> SVG group of the building


def pos(node_id):
    return nodes[node_id]["x"] + OFFSET[0], nodes[node_id]["y"] + OFFSET[1]


def size(node_id):
    return 14 + nodes[node_id]["students"] / 14


def name(node_id):
    return nodes[node_id]["name"]


# ---------- Drawing the map ----------

DEFS = """
<radialGradient id="ground" cx="50%" cy="40%" r="75%">
  <stop offset="0" stop-color="#17171d"/><stop offset=".6" stop-color="#0d0d11"/><stop offset="1" stop-color="#050507"/>
</radialGradient>
<linearGradient id="dawnSky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#ff9a5a" stop-opacity=".55"/><stop offset=".5" stop-color="#6b4a7a" stop-opacity=".25"/><stop offset="1" stop-color="#1b2540" stop-opacity="0"/>
</linearGradient>
<radialGradient id="moonGlow"><stop offset="0" stop-color="rgba(239,230,207,.35)"/><stop offset="1" stop-color="rgba(239,230,207,0)"/></radialGradient>
<radialGradient id="bloodAura"><stop offset="0" stop-color="rgba(255,30,40,.55)"/><stop offset=".55" stop-color="rgba(208,16,30,.18)"/><stop offset="1" stop-color="rgba(208,16,30,0)"/></radialGradient>
<radialGradient id="fog"><stop offset="0" stop-color="rgba(190,190,210,.10)"/><stop offset="1" stop-color="rgba(190,190,210,0)"/></radialGradient>
<radialGradient id="vignette" cx="50%" cy="50%" r="70%"><stop offset=".6" stop-color="rgba(0,0,0,0)"/><stop offset="1" stop-color="rgba(0,0,0,.75)"/></radialGradient>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="glow-soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
"""


def draw_map():
    board = by_id("map")
    board.innerHTML = ""
    svg("defs", None, board).innerHTML = DEFS
    full = {"x": 0, "y": 0, "width": 1000, "height": 720}
    svg("rect", {**full, "fill": "url(#ground)", "class": "frame"}, board)
    svg("rect", {**full, "id": "dawn", "fill": "url(#dawnSky)", "opacity": 0, "class": "frame"}, board)
    moon = svg("g", {"id": "moon"}, board)
    for cx, cy, r, fill in ((905, 70, 70, "url(#moonGlow)"), (905, 70, 30, "#efe6cf"),
                            (893, 62, 6, "#d8ccb0"), (915, 82, 4, "#d8ccb0")):
        svg("circle", {"cx": cx, "cy": cy, "r": r, "fill": fill}, moon)
    draw_bats(board)
    svg("rect", {"id": "fence", "x": 18, "y": 18, "width": 964, "height": 684, "rx": 26, "fill": "none",
                 "stroke": "#2b2622", "stroke-width": 3, "stroke-dasharray": "2 9"}, board)
    draw_scenery(board)

    zones = svg("g", {"id": "zones"}, board)
    for zone, (x, y) in {"entrance": (430, 95), "academic": (110, 170), "campus life": (735, 300),
                         "dorms": (900, 215), "sports": (520, 705)}.items():
        svg("text", {"x": x, "y": y, "class": "zone-name", "text-anchor": "middle"}, zones, zone.upper())

    roads = svg("g", {"id": "roads"}, board)
    for a, b in campus["edges"]:
        (ax, ay), (bx, by) = pos(a), pos(b)
        line = {"x1": ax, "y1": ay, "x2": bx, "y2": by}
        group = svg("g", {"data-edge": f"{a}|{b}"}, roads)
        svg("line", {**line, "class": "road"}, group)
        svg("line", {**line, "class": "road-line"}, group)
        svg("line", {**line, "class": "road-blood", "visibility": "hidden"}, group)
        svg("text", {"x": (ax + bx) / 2, "y": (ay + by) / 2, "class": "road-x", "visibility": "hidden"}, group, "✖")

    layer = svg("g", {"id": "buildings"}, board)
    for index, node in enumerate(campus["nodes"]):
        draw_building(layer, node["id"], index)
    svg("g", {"id": "effects"}, board)
    svg("ellipse", {"cx": 300, "cy": 520, "rx": 420, "ry": 110, "fill": "url(#fog)", "class": "fog",
                    "pointer-events": "none"}, board)
    svg("ellipse", {"cx": 760, "cy": 260, "rx": 380, "ry": 90, "fill": "url(#fog)", "class": "fog two",
                    "pointer-events": "none"}, board)
    svg("rect", {**full, "fill": "url(#vignette)", "pointer-events": "none", "class": "frame"}, board)


def draw_bats(board):
    group = svg("g", {"class": "bats", "pointer-events": "none"}, board)
    for i, (dx, dy) in enumerate([(0, 0), (30, 14), (-22, 22)]):
        svg("path", {"d": "M0 0 q6 -7 12 0 q3 -3 4 0 q1 -3 4 0 q6 -7 12 0 q-8 4 -16 6 q-8 -2 -16 -6z",
                     "class": "bat", "style": f"animation-delay:{i * 0.6}s", "transform": f"translate({dx} {dy})",
                     "fill": "#0a0a0d"}, group)


def draw_scenery(board):
    group = svg("g", {"opacity": 0.9}, board)
    for x, y, s in [(60, 80, 1), (250, 70, .8), (985, 575, .9), (40, 690, 1.1), (960, 640, 1), (400, 700, .8), (780, 150, .7)]:
        tree = (f"M{x} {y} l0 -{34 * s} M{x} {y - 20 * s} l-{12 * s} -{12 * s} "
                f"M{x} {y - 26 * s} l{11 * s} -{13 * s} M{x - 6 * s} {y - 26 * s} l-{5 * s} -{8 * s}")
        svg("path", {"d": tree, "stroke": "#25211d", "stroke-width": 3 * s, "stroke-linecap": "round", "fill": "none"}, group)
    for x, y in [(820, 690), (850, 696), (880, 688), (835, 670), (865, 674)]:
        svg("path", {"d": f"M{x - 7} {y} v-14 a7 7 0 0 1 14 0 v14 z", "fill": "#26242b", "stroke": "#34313a"}, group)


def draw_building(layer, node_id, index):
    x, y = pos(node_id)
    s = size(node_id)
    group = svg("g", {"class": "building", "transform": f"translate({x} {y})", "data-id": node_id}, layer)
    house = svg("g", {"class": "house"}, group)
    svg("circle", {"r": s * 2.4, "class": "aura"}, house)
    svg("rect", {"x": -s, "y": -s * 0.6, "width": 2 * s, "height": 1.3 * s, "rx": 2, "class": "body"}, house)
    svg("polygon", {"points": f"{-s - 4},{-s * 0.6} 0,{-s * 1.35} {s + 4},{-s * 0.6}", "class": "roof"}, house)
    for r, wy in enumerate((-s * 0.32, s * 0.2)):
        for c, wx in enumerate((-s * 0.62, s * 0.22)):
            dark = (index + r * 2 + c) % 5 == 0
            svg("rect", {"x": wx, "y": wy, "width": s * 0.4, "height": s * 0.32, "class": "win",
                         "style": "opacity:.15" if dark else ""}, house)
    for angle in (-14, 14):
        svg("rect", {"x": -s - 6, "y": -4, "width": 2 * s + 12, "height": 7, "class": "plank",
                     "transform": f"rotate({angle})"}, house)
    svg("g", {"class": "pips", "transform": f"translate(0 {-s * 1.35 - 10})"}, group)
    svg("text", {"y": -s * 1.55, "class": "zed"}, group, "🧟")
    svg("text", {"y": s * 0.7 + 16, "class": "name"}, group, name(node_id))
    svg("text", {"y": s * 0.7 + 29, "class": "count"}, group, f"{nodes[node_id]['students']} students")
    svg("title", None, group, f"{name(node_id)} · {nodes[node_id]['students']} students · click to barricade")
    dom.on(group, "click", lambda event: on_building_click(node_id))
    by_building[node_id] = group


# ---------- Levels and stars ----------

def star_text(n):
    return "★" * n + "☆" * (3 - n)


def save_stars(level_id, stars):
    best = dom.storage_get(SAVE_KEY, {})
    best[level_id] = max(best.get(level_id, 0), stars)
    dom.storage_set(SAVE_KEY, best)


def show_levels():
    stop_auto()
    stars = dom.storage_get(SAVE_KEY, {})
    box = by_id("level-list")
    box.innerHTML = ""
    for i, level in enumerate(levels):
        unlocked = i == 0 or stars.get(levels[i - 1]["id"], 0) > 0
        card = dom.h("button.level-card", None,
                     dom.h("span.lv-name", text=("" if unlocked else "🔒 ") + level["name"]),
                     dom.h("span.lv-map", text=f"{level['map']} · {level['rules']['dawn']} hours · goal {level['goal']}%"),
                     dom.h("span.lv-stars", text=star_text(stars.get(level["id"], 0))))
        card.disabled = not unlocked
        dom.on(card, "click", lambda event, level=level: choose_level(level))
        box.appendChild(card)
    by_id("end").classList.add("hidden")
    by_id("levels").classList.remove("hidden")


def choose_level(level):
    sound.start()
    by_id("levels").classList.add("hidden")
    start_level(level)


def start_level(level):
    game.level = level
    new_night()
    by_id("lesson-map").textContent = f"{level['map']} · {level['rules']['dawn']} hours until dawn"
    by_id("lesson-title").textContent = level["name"]
    by_id("lesson-text").textContent = level["lesson"]
    by_id("lesson-goal").textContent = f"Win: keep {level['goal']}% of the students human."
    by_id("note").replaceWith(note_element(level.get("note"), "note"))
    mark_note_found(level["id"])
    by_id("lesson").classList.remove("hidden")


# ---------- The story: one piece of evidence per level ----------

def note_element(note, ident=""):
    box = dom.h("div")
    if ident:
        box.id = ident
    if not note:
        box.className = "hidden-page"
        return box
    box.className = f"note {note['kind']}"
    box.appendChild(dom.h("p.note-title", text=note["title"]))
    for line in note["lines"]:
        box.appendChild(dom.h("p", text=line))
    box.appendChild(dom.h("p.note-hint", text=f"💡 {note['hint']}"))
    return box


def mark_note_found(level_id):
    found = set(dom.storage_get(NOTES_KEY, []))
    found.add(level_id)
    dom.storage_set(NOTES_KEY, sorted(found))
    render_dossier(found)


def render_dossier(found=None):
    found = set(dom.storage_get(NOTES_KEY, [])) if found is None else found
    box = by_id("dossier")
    box.innerHTML = ""
    for level in levels:
        if not level.get("note"):
            continue
        if level["id"] in found:
            box.appendChild(note_element(level["note"]))
        else:
            box.appendChild(dom.h("p.locked", text=f"🔒 {level['name']}: not found yet"))


def show_ending():
    by_id("end").classList.add("hidden")
    by_id("ending").classList.remove("hidden")
    sound.scream(0.2, 0.12)
    lightning()


def frame_level():
    """Show only this level's buildings, and zoom the map on them."""
    ids = list(game.snap["status"])
    in_level = set(ids)
    for node_id, group in by_building.items():
        if node_id not in in_level:
            group.setAttribute("class", "building offmap")     # forget the previous level's state
        group.classList.toggle("offmap", node_id not in in_level)
    for group in document.querySelectorAll("[data-edge]"):
        a, b = group.dataset.edge.split("|")
        group.classList.toggle("offmap", not (a in in_level and b in in_level))
    whole = len(ids) == len(campus["nodes"])
    by_id("zones").classList.toggle("offmap", not whole)
    by_id("fence").classList.toggle("offmap", not whole)

    def set_box(x, y, w, h):
        by_id("map").setAttribute("viewBox", f"{x} {y} {w} {h}")
        # Ground and vignette follow the zoom; a wide margin covers any screen shape.
        for rect in document.querySelectorAll(".frame"):
            for key, value in (("x", x - w), ("y", y - h / 2), ("width", 3 * w), ("height", 2 * h)):
                rect.setAttribute(key, str(value))

    if whole:
        set_box(0, 0, 1000, 720)
        return
    xs, ys = [pos(i)[0] for i in ids], [pos(i)[1] for i in ids]
    pad = 90
    set_box(min(xs) - pad, min(ys) - pad - 30, max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad + 30)


# ---------- Game flow ----------

def new_night():
    stop_auto()
    dom.cancel(game.replay_timer)
    game.advice = set()
    by_id("twist").classList.add("hidden")
    by_id("board").classList.remove("blackout", "covered")
    game.snap = json.loads(api.new_night(random.randrange(10**6), game.level["id"]))
    game.phase = "night"
    game.hidden = set()
    game.busy = False
    by_id("log").innerHTML = ""
    by_id("compare").innerHTML = ""
    by_id("end").classList.add("hidden")
    by_id("board").classList.toggle("no-strength", game.level["rules"].get("break_chance") == 0)
    frame_level()
    open_report("Before the first hour")
    pz = game.snap["patient_zero"]
    say(f"11 p.m. A zombie is loose in the {name(pz)}!" if pz
        else "11 p.m. Someone was bitten on campus. Nobody knows where.", "bad")
    game.report_open = False
    render()


def toggle_auto():
    if game.phase != "night":
        return
    sound.start()
    if game.timer:
        stop_auto()
    else:
        game.timer = dom.every(AUTO_MS, next_hour)
        next_hour()
    render()


def stop_auto():
    dom.stop(game.timer)
    game.timer = None


def on_building_click(node_id):
    # Off-map buildings are not part of this level.
    if game.phase != "night" or game.busy or node_id not in game.snap["status"]:
        return
    sound.start()
    if game.armed:                    # medic-kit mode: cure the clicked building
        snap = json.loads(api.heal_building(node_id))
        game.armed = False
        game.snap = snap
        if snap["result"] == "cured":
            pulse(node_id, "cured")
            sound.cure()
            say(f"💉 Cure administered at the {name(node_id)}. It's holding!", "good")
        else:
            toast(snap["result"])
        render()
        return
    snap = json.loads(api.place_barricade(node_id))
    result = snap["result"]
    if result in ("barricaded", "reinforced"):
        game.snap = snap
        sound.hammer()
        pulse(node_id, "nailed")
        say(f"{'Barricade up at' if result == 'barricaded' else 'Reinforced'} the {name(node_id)}.")
        render()
    elif result == "removed":
        game.snap = snap
        sound.plank()
        say(f"Planks taken back from the {name(node_id)}.")
        render()
    else:
        toast(result)


def toggle_medic_kit():
    game.armed = not game.armed
    render()


def next_hour():
    if game.phase != "night" or game.busy:
        return
    sound.start()
    game.busy = True                  # no clicks while the hour is animated

    def unlock():
        game.busy = False
        render()
    later(BITE_MS + 250, unlock)

    snap = json.loads(api.next_hour())
    open_report(f"Hour {snap['hour']} report")
    report = snap["report"]
    game.snap = snap

    if snap["message"]:
        sound.radio()
        say(f"📻 {snap['message']}", "event")
        if report.get("crowded"):
            later(450, sound.crowd)
            pulse(report["crowded"], "crowd", 2600)
    if report.get("warning"):
        sound.radio()
        say(f"📻 {report['warning']}", "event")
    if report.get("kits_lost"):
        say("💉 The Infirmary fell. The medic kits are lost.", "bad")
    if report.get("twist"):
        twist = report["twist"]
        say(f"⚠ {twist['text']}", "bad")
        later(BITE_MS + 150, lambda: show_twist(twist))
    # Now and then on the big map: lightning and thunder.
    if len(snap["status"]) == len(campus["nodes"]) and random.random() < 0.18:
        lightning()

    # Buildings that turn: shake, flash, growl.
    if report["turned"]:
        sound.growl()
        shake()
        for node_id in report["turned"]:
            pulse(node_id, "turning")
            splatter(node_id)
        pz = snap["patient_zero"]
        first = pz in report["turned"] and snap["hour"] == 1
        say(f"Patient zero was in the {name(pz)}! It has turned." if first
            else f"{', '.join(name(i) for i in report['turned'])} turned.", "bad")

    # Bites travel along the roads before the target looks infected.
    bites = report["bites"]
    game.hidden = {target for _, target in bites}
    for i, (source, target) in enumerate(bites):
        travel(source, target, i * 120)
    for i in range(min(3, len(bites))):
        sound.scream(BITE_MS / 1000 + i * 0.35, 0.08 - i * 0.015)

    def reveal():
        game.hidden = set()
        render()
    later(BITE_MS + len(bites) * 120, reveal)
    if bites:
        say(f"Screams near the {', '.join(name(t) for _, t in bites)}.", "bad")

    # Barricades under attack.
    for i, pair in enumerate(report["attacks"][:4]):
        target = next((n for n in pair if n in snap["barricades"] or n in report["broken"]), pair[1])
        later(200 + i * 180, lambda target=target: (sound.thud(), pulse(target, "hit")))
    hammered = list(dict.fromkeys(n for pair in report["attacks"] for n in pair if n in snap["barricades"]))
    if hammered:
        holds = "" if game.level["rules"].get("break_chance") == 0 else " for now"
        say(f"🔨 Zombies hammer the barricade at the {', '.join(name(n) for n in hammered)}. It holds{holds}.")
    for node_id in report["broken"]:
        later(500, lambda node_id=node_id: (sound.crack(), pulse(node_id, "breaking")))
        say(f"The barricade at the {name(node_id)} broke!", "bad")
    if report["new_planks"]:
        later(300, sound.plank)
        say("📦 A box of planks was dropped near the gate.", "good")

    render()
    sound.heartbeat(0.15 + 0.35 * zombie_share())
    if not by_id("report-lines").children.length:
        say("A quiet hour. Too quiet.")
    game.report_open = False
    if snap["over"]:
        later(BITE_MS + 400, finish)


def show_twist(twist):
    """The level's scripted surprise: a big banner, thunder, and the buildings it touched."""
    by_id("twist-title").textContent = TWIST_TITLES.get(twist["type"], "Something is wrong")
    by_id("twist-text").textContent = twist["text"]
    by_id("twist").classList.remove("hidden")
    lightning()
    shake()
    sound.scream(0.1, 0.1)
    if twist["type"] == "blackout":
        dom.restart_class(by_id("board"), "blackout")
    for node_id in twist["nodes"]:
        pulse(node_id, "turning", 1600)
        if twist["type"] != "open_door":
            splatter(node_id)
    dom.cancel(game.twist_timer)
    game.twist_timer = later(4200, lambda: by_id("twist").classList.add("hidden"))
    render()


def finish():
    stop_auto()
    game.phase = "over"
    render()
    snap = game.snap
    pct = round(100 * snap["saved"] / snap["total"])
    stars = snap["stars"] or 0
    index = levels.index(game.level)
    if stars:
        save_stars(game.level["id"], stars)
        sound.win()
    else:
        sound.lose()
    by_id("end-kicker").textContent = "Dawn breaks" if snap["hour"] >= snap["dawn"] else "The outbreak is over"
    by_id("end-title").textContent = "You held the line" if stars else "The campus fell"
    reveal = (f"Patient zero was in the {name(snap['patient_zero'])}."
              if snap["patient_zero"] and game.level["rules"].get("hidden") else "")
    by_id("end-text").textContent = f"{pct}% of the students are still human (goal: {snap['goal']}%). {reveal}"
    by_id("end-rank").textContent = star_text(stars)
    last = index == len(levels) - 1
    onward = by_id("btn-onward")
    if stars and not last:
        onward.textContent, game.onward = "Next level ▶", lambda: start_level(levels[index + 1])
    elif stars:
        onward.textContent, game.onward = "Read the last page ▶", show_ending
    else:
        onward.textContent, game.onward = "Levels", show_levels
    show_debrief()
    later(500, lambda: by_id("end").classList.remove("hidden"))


# ---------- Dawn debrief ----------

def show_debrief():
    """Draw the 3 curves (you, best defense, doing nothing) and the key moments."""
    d = json.loads(api.dawn_debrief())
    game.debrief = d
    chart = by_id("chart")
    chart.innerHTML = ""
    W, H, L, R, T, B = 440, 200, 34, 12, 10, 26
    hours = max(len(d["mine"]), len(d["best"]), len(d["nothing"])) - 1

    def x(hour):
        return L + (W - L - R) * hour / max(1, hours)

    def y(value):
        return T + (H - T - B) * (1 - value / d["total"])

    for pct in (0, 50, 100):
        level_y = y(d["total"] * pct / 100)
        svg("line", {"x1": L, "x2": W - R, "y1": level_y, "y2": level_y, "class": "axis"}, chart)
        svg("text", {"x": L - 6, "y": level_y + 3, "text-anchor": "end"}, chart, f"{pct}%")
    for hour in range(0, hours + 1, max(1, math.ceil(hours / 6))):
        svg("text", {"x": x(hour), "y": H - 8, "text-anchor": "middle"}, chart, f"{hour}h")

    def draw(values, color, **extra):
        points = " ".join(f"{x(h)},{y(v)}" for h, v in enumerate(values))
        line = svg("polyline", {"points": points, "class": "line", "stroke": color, **extra}, chart)
        if "stroke-dasharray" not in extra:          # the line draws itself from left to right
            length = line.getTotalLength()
            line.style.strokeDasharray = str(length)
            line.animate(dom.js_obj([{"strokeDashoffset": length}, {"strokeDashoffset": 0}]),
                         dom.js_obj({"duration": 1400, "easing": "ease-out"}))

    draw(d["nothing"], "#d0101e", **{"stroke-dasharray": "5 4", "opacity": 0.8})
    draw(d["best"], "#ffd36b")
    draw(d["mine"], "#5fd17a", **{"stroke-width": 3.5})

    def pct(value):
        return round(100 * value / d["total"])

    box = by_id("moments")
    box.innerHTML = ""
    summary = (f"You saved {pct(d['mine'][-1])}%. The best defense found saved {pct(d['best'][-1])}% on average "
               f"(strategy: {d['policy']}). Doing nothing: {pct(d['nothing'][-1])}%.")
    for text in [summary, *d["moments"]]:
        box.appendChild(dom.h("li", text=text))
    by_id("debrief").classList.remove("hidden-page")


def replay_best():
    """Replay one night played by the best strategy, fast, with its barricades flashing yellow."""
    frames = (game.debrief or {}).get("replay")
    if not frames:
        return
    by_id("end").classList.add("hidden")
    game.phase = "replay"
    open_report("Replay: the best defense")
    say(f"👁 Replay of a night played by the computer ({game.debrief['policy']}).", "good")
    game.report_open = False
    state = {"i": 0, "before": {}}

    def step():
        frame = frames[state["i"]]
        game.advice = {n for n in frame["barricades"] if n not in state["before"]}
        state["before"] = frame["barricades"]
        saved = sum(nodes[n]["students"] for n, s in frame["status"].items() if s != "zombie")
        game.snap = {**game.snap, "status": frame["status"], "barricades": frame["barricades"],
                     "hour": frame["hour"], "saved": saved}
        if game.advice:
            sound.hammer()
        render()
        state["i"] += 1
        if state["i"] < len(frames):
            game.replay_timer = later(900, step)
        else:
            game.replay_timer = later(1500, end_replay)

    def end_replay():
        game.advice = set()
        game.phase = "over"
        render()
        by_id("end").classList.remove("hidden")

    step()


# ---------- Effects ----------

def travel(source, target, delay):
    """A red orb runs along the road from the zombie to the bitten building."""
    (ax, ay), (bx, by) = pos(source), pos(target)
    orb = svg("circle", {"r": 7, "class": "orb", "cx": ax, "cy": ay}, by_id("effects"))
    begin = performance.now() + delay
    later(delay + BITE_MS - 100, sound.bite)

    def frame(now):
        t = min(1, max(0, (now - begin) / BITE_MS))
        ease = t * t * (3 - 2 * t)
        orb.setAttribute("cx", str(ax + (bx - ax) * ease))
        orb.setAttribute("cy", str(ay + (by - ay) * ease))
        if t < 1:
            dom.next_frame(frame)
        else:
            orb.remove()
            pulse(target, "bitten")
    dom.next_frame(frame)


def pulse(node_id, cls, ms=1000):
    """Play a short CSS animation on a building."""
    group = by_building[node_id]
    dom.restart_class(group, cls)
    later(ms, lambda: group.classList.remove(cls))


def splatter(node_id):
    """Drops of blood fly out of a building when it turns."""
    x, y = pos(node_id)
    for _ in range(14):
        angle, dist = random.random() * math.tau, 25 + random.random() * 45
        drop = svg("circle", {"cx": x, "cy": y, "r": 2 + random.random() * 4, "class": "blood"}, by_id("effects"))
        move = f"translate({math.cos(angle) * dist}px, {math.sin(angle) * dist + 18}px)"
        animation = drop.animate(dom.js_obj([{"transform": "translate(0,0)", "opacity": 1},
                                             {"transform": move, "opacity": 0}]),
                                 dom.js_obj({"duration": 900 + random.random() * 400,
                                             "easing": "cubic-bezier(.2,.7,.4,1)"}))
        animation.finished.then(dom.create_once_callable(lambda _, drop=drop: drop.remove()))


def lightning():
    dom.restart_class(by_id("lightning"), "on")
    sound.thunder()


def shake():
    dom.restart_class(by_id("board"), "shake")
    dom.restart_class(by_id("flash"), "on")


def zombie_share():
    status = game.snap["status"]
    return sum(s == "zombie" for s in status.values()) / len(status)


# ---------- Screen updates ----------

def render():
    snap = game.snap
    night = game.phase == "night"
    status = snap["status"]
    blocked_pairs = {frozenset(pair) for pair in snap["blocked"]}
    threatened = set()
    for a, b in campus["edges"]:
        if a not in status or b not in status or frozenset((a, b)) in blocked_pairs:
            continue
        if status[a] == "zombie" and status[b] == "human":
            threatened.add(b)
        if status[b] == "zombie" and status[a] == "human":
            threatened.add(a)
    for node_id, state in status.items():
        hidden = node_id in game.hidden
        group = by_building[node_id]
        keep = [c for c in ("turning", "bitten", "hit", "breaking", "nailed") if group.classList.contains(c)]
        barricaded = node_id in snap["barricades"]
        classes = ["building", "human" if hidden else state, "barricaded" if barricaded else "",
                   "danger" if node_id in threatened and not barricaded and not hidden and night else "",
                   "hunted" if snap.get("hunted") == node_id else "",
                   "advice" if node_id in game.advice else "", *keep]
        group.setAttribute("class", " ".join(c for c in classes if c))
        draw_pips(group, snap["barricades"].get(node_id, 0))
    for group in document.querySelectorAll("[data-edge]"):
        a, b = group.dataset.edge.split("|")
        if a not in status or b not in status:
            continue
        is_blocked = frozenset((a, b)) in blocked_pairs
        bloody = status[a] == "zombie" and status[b] == "zombie"
        group.querySelector(".road").setAttribute("class", "road blocked" if is_blocked else "road")
        group.querySelector(".road-blood").setAttribute("visibility", "visible" if bloody else "hidden")
        group.querySelector(".road-x").setAttribute("visibility", "visible" if is_blocked else "hidden")

    by_id("board").classList.toggle("covered", bool(snap.get("dark")) and night)
    music.set_tension(zombie_share() * 2 if night else 0)   # faster, darker music as the campus falls

    # Night slowly turns into dawn.
    progress = snap["hour"] / snap["dawn"]
    by_id("dawn").setAttribute("opacity", f"{progress * 0.9:.2f}")
    by_id("moon").setAttribute("transform", f"translate(0 {progress * 120})")

    share = 100 * snap["saved"] / snap["total"]
    by_id("survivors").textContent = f"{snap['saved']} / {snap['total']}"
    by_id("bar-fill").style.width = f"{share}%"
    by_id("bar-fill").style.background = "" if share >= snap["goal"] else "linear-gradient(90deg,#a3261f,#e0662f)"
    by_id("goal").textContent = str(snap["goal"])
    render_mission(snap)
    by_id("clock").textContent = f"{snap['dawn'] - snap['hour']}h"
    by_id("planks").textContent = f"🪵 {snap['planks']}"
    by_id("kits").textContent = str(snap["medkits"])
    kits = snap["medkits"] > 0 and night
    by_id("btn-medkit").disabled = not kits
    by_id("btn-medkit").style.opacity = "1" if kits else "0.4"
    by_id("map").style.cursor = "crosshair" if game.armed else ""
    by_id("guide-medkit").classList.toggle("hidden", not game.level["rules"].get("medkits"))

    by_id("btn-next").disabled = not night or game.busy
    by_id("btn-next").classList.toggle("ready", night and snap["planks"] == 0 and not game.timer)
    by_id("btn-auto").disabled = not night
    by_id("btn-auto").textContent = f"Auto play: {'on' if game.timer else 'off'}"
    by_id("btn-auto").classList.toggle("on", bool(game.timer))
    by_id("level-name").textContent = game.level["name"]
    breakable = game.level["rules"].get("break_chance") != 0
    by_id("briefing").textContent = (
        "The night is over. Count the survivors." if not night
        else "Take your time: nothing moves until you press Next hour. Spend your planks first." if snap["hour"] == 0
        else "Red dashed buildings are next to a zombie. Protect them, then press Next hour.")
    by_id("hint").textContent = (
        "" if not night
        else "Click a bitten (orange) building to cure it" if game.armed
        else "No planks left · press Next hour ⏭" if snap["planks"] == 0
        else f"Click = 🪵 barricade · click again = undo{' · next hours: click = stronger' if breakable else ''} · then Next hour ⏭")
    by_id("hint").classList.toggle("hidden", not night)


def render_mission(snap):
    """The 3 star targets of the level, lit up while the player is above them."""
    pct = round(100 * snap["saved"] / snap["total"])
    labels = ["", " · near best", " · beat the best"]
    box = by_id("mission")
    box.innerHTML = ""
    for i, need in enumerate(snap["targets"]):
        row = dom.h("div.mission-row.ok" if pct >= need else "div.mission-row", None,
                    dom.h("span", None, "Keep ", dom.h("b", text=f"{need}%"), " human",
                          dom.h("small.muted", text=labels[i])),
                    dom.h("span.st", text="★" * (i + 1)))
        box.appendChild(row)
    by_id("mission-tip").textContent = f"Now: {pct}% human · {snap['dawn'] - snap['hour']} hours until dawn"


def draw_pips(group, strength):
    """Little squares above a roof: how strong the barricade still is."""
    pips = group.querySelector(".pips")
    if int(pips.getAttribute("data-n") or 0) == strength:
        return
    pips.setAttribute("data-n", str(strength))
    pips.innerHTML = ""
    for i in range(strength):
        svg("rect", {"x": i * 9 - strength * 4.5, "y": -4, "width": 7, "height": 7, "rx": 1.5, "class": "pip"}, pips)


def say(text, kind=""):
    """Add a line to the radio log, and to the hour report while it is open."""
    line = dom.h("p", text=text)
    line.className = kind
    by_id("log").prepend(line)
    if not document.querySelector('.tab[data-tab="radio"]').classList.contains("active"):
        by_id("radio-dot").classList.remove("hidden")
    if game.report_open:
        by_id("report-lines").appendChild(line.cloneNode(True))


def open_report(title):
    by_id("report-title").textContent = title
    by_id("report-lines").innerHTML = ""
    by_id("report").classList.remove("hidden")
    game.report_open = True


def toast(text):
    by_id("toast").textContent = text
    by_id("toast").classList.remove("hidden")
    dom.cancel(game.toast_timer)
    game.toast_timer = later(2600, lambda: by_id("toast").classList.add("hidden"))


# ---------- The science panel ----------

def show_tip():
    tip = json.loads(api.tip(None))
    for node_id in tip:
        pulse(node_id, "tip")
        later(1000, lambda node_id=node_id: pulse(node_id, "tip"))
    say(f"Most shortest paths go through {', '.join(name(n) for n in tip)}.", "good")


def run_comparison():
    start = game.snap["patient_zero"] or "amphis"
    box = by_id("compare")
    box.innerHTML = ""
    box.appendChild(dom.h("p.small-text", text="Simulating 300 nights..."))

    def simulate():
        results = json.loads(api.simulate_strategies(start, game.level["rules"]["p"], 1))
        box.innerHTML = ""
        box.appendChild(dom.h("p.small-text",
                              text=f"Outbreak from the {name(start)}, no plank limit, barricades never break:"))
        for i, (strategy, saved) in enumerate(results.items()):
            bar = dom.h("div.cmp-bar", {"style": f"width:0;background:{STRATEGY_COLORS[i]}"})
            box.appendChild(dom.h("div.cmp-row", None, f"{strategy}: ", dom.h("b", text=str(saved)), " saved", bar))
            dom.next_frame(lambda _, bar=bar, saved=saved: setattr(bar.style, "width", f"{100 * saved / campus['total']}%"))
    later(50, simulate)


# ---------- Buttons and keys ----------

def switch_tab(tab):
    for other in document.querySelectorAll(".tab"):
        other.classList.toggle("active", other.dataset.tab == tab.dataset.tab)
    for page in document.querySelectorAll(".tab-page"):
        page.classList.toggle("hidden-page", page.dataset.page != tab.dataset.tab)
    if tab.dataset.tab == "radio":
        by_id("radio-dot").classList.add("hidden")


def toggle_sound():
    sound.muted = not sound.muted
    by_id("btn-sound").textContent = "🔇" if sound.muted else "🔊"
    music.refresh()


def toggle_music():
    sound.start()
    music.on = not music.on
    by_id("btn-music").classList.toggle("off", not music.on)
    music.refresh()


def on_key(event):
    if event.code != "Space" or document.querySelector(".overlay:not(.hidden)"):
        return
    event.preventDefault()
    next_hour()


def enable_resizer():
    """Drag the bar between the map and the panel to resize the panel (remembered)."""
    width = dom.storage_get(PANEL_KEY, None)
    if width:
        document.body.style.setProperty("--panel-w", width)

    def move(event):
        new = min(max(window.innerWidth - event.clientX - 14, 280), window.innerWidth * 0.5)
        document.body.style.setProperty("--panel-w", f"{new}px")

    def up(event):
        document.body.classList.remove("resizing")
        window.removeEventListener("pointermove", mover)
        dom.storage_set(PANEL_KEY, document.body.style.getPropertyValue("--panel-w"))

    mover = dom.create_proxy(move)

    def down(event):
        event.preventDefault()
        document.body.classList.add("resizing")
        window.addEventListener("pointermove", mover)
        dom.on(window, "pointerup", up, {"once": True})

    dom.on(by_id("resizer"), "pointerdown", down)


def connect_buttons():
    actions = {
        "btn-next": next_hour, "btn-replay": replay_best, "btn-auto": toggle_auto,
        "btn-restart": new_night, "btn-levels": show_levels, "btn-again": new_night,
        "btn-close": lambda: by_id("end").classList.add("hidden"),
        "btn-play": lambda: (sound.start(), by_id("lesson").classList.add("hidden")),
        "btn-medkit": toggle_medic_kit, "btn-tip": show_tip, "btn-compare": run_comparison,
        "btn-sound": toggle_sound, "btn-music": toggle_music,
        "btn-onward": lambda: game.onward(),
        "btn-ending": lambda: (by_id("ending").classList.add("hidden"), show_levels()),
    }
    for ident, action in actions.items():
        dom.click(ident, action)
    for tab in document.querySelectorAll(".tab"):
        dom.on(tab, "click", lambda event, tab=tab: switch_tab(tab))
    dom.on(document, "keydown", on_key)
    enable_resizer()


def start():
    """Draw the campus, connect the buttons, and open the level menu."""
    draw_map()
    connect_buttons()
    game.level = levels[0]
    game.onward = show_levels
    new_night()
    render_dossier()
    by_id("loading").classList.add("hidden")
    show_levels()
