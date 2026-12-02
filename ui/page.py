"""Build the whole page (header, map, side panel, overlays) from Python."""

from js import document

from ui.dom import h, svg

WEB_PATHS = [
    ("M0 0L160 40M0 0L130 105M0 0L85 150M0 0L30 160M0 0L160 5", None),
    ("M0 34Q18 26 32 8L35 0M0 64Q35 52 60 15L64 2M0 96Q52 78 90 25L96 8M0 128Q68 104 120 33L128 12", None),
    ("M0 34Q14 38 22 46Q28 30 46 26Q56 14 33 9M0 64Q26 70 41 84Q52 55 85 48Q102 28 62 17", ".7"),
]


def spider_web(corner):
    """A spider web drawn with three SVG paths, for one top corner of the map."""
    box = h(f"div.corner.{corner}")
    drawing = svg("svg", {"class": "web", "viewBox": "0 0 160 160", "aria-hidden": "true"}, box)
    group = svg("g", {"fill": "none", "stroke": "currentColor", "stroke-width": 1.1}, drawing)
    for path, opacity in WEB_PATHS:
        svg("path", {"d": path, **({"opacity": opacity} if opacity else {})}, group)
    return box


def stat(label, ident, cls="value wood", text="0", goal=False):
    label_node = (h("span.label", None, "Survivors · goal ", h("b#goal", text="50"), "%") if goal
                  else h("span.label", text=label))
    value = h(f"span#{ident}", {"class": cls}, text=text)
    return h("div.stat", None, label_node, value)


def header():
    return h("header.hud", None,
             h("span.logo.small", text="🎃 ZombieOutbreak"),
             stat("", "survivors", "value green", goal=True),
             h("div.stat.wide", None, h("div.bar", None, h("div#bar-fill"))),
             stat("Until dawn", "clock", "value", "12h"),
             stat("Planks", "planks"),
             stat("Kits", "kits"),
             h("button#btn-music.icon-btn", {"title": "Music on / off"}, text="🎵"),
             h("button#btn-sound.icon-btn", {"title": "All sound on / off"}, text="🔊"))


def board():
    decor = h("div.decor", {"aria-hidden": "true"},
              h("div.fog"), spider_web("tl"), spider_web("tr"),
              h("div.spider", None, h("span.thread"), h("span.body", text="🕷️")),
              h("div.pumpkin.p1", text="🎃"), h("div.pumpkin.p2", text="🎃"),
              *[h(f"div.bat.b{i}", text="🦇") for i in (1, 2, 3)])
    campus_map = svg("svg", {"id": "map", "viewBox": "0 0 1000 720", "preserveAspectRatio": "xMidYMid meet",
                             "role": "img", "aria-label": "Campus map"})
    return h("section#board.board", None, campus_map, decor,
             h("div#flash.flash"), h("div#lightning.lightning"), h("div#toast.toast.hidden"),
             h("div#twist.twist.hidden", None, h("b#twist-title"), h("span#twist-text")),
             h("div#hint.hint"))


def legend_row(swatch, text):
    return h("span", None, h(f"i.sw.{swatch}"), text)


def panel():
    tonight = h("div.card", None,
                h("h2#level-name", text="Tonight"),
                h("p#briefing.briefing"),
                h("div.actions", None,
                  h("button#btn-next.primary.big", None, "Next hour ⏭ ", h("small", text="(Space)")),
                  h("button#btn-auto.ghost", text="Auto play: off"),
                  h("button#btn-medkit", {"disabled": ""}, text="💉 Medic Kit"),
                  h("div.actions.row", None, h("button#btn-restart.ghost", text="Restart"),
                    h("button#btn-levels.ghost", text="Levels"))),
                h("div#report.report.hidden", None, h("h3#report-title"), h("div#report-lines")))
    mission = h("div.card", None, h("h2", text="Mission"), h("div#mission.mission"), h("p#mission-tip.mission-tip"))

    tabs = h("div.tabs", {"role": "tablist"},
             h("button.tab.active", {"data-tab": "guide", "role": "tab"}, text="📖 Guide"),
             h("button.tab", {"data-tab": "radio", "role": "tab"}, "📻 Radio ", h("span#radio-dot.dot.hidden")),
             h("button.tab", {"data-tab": "science", "role": "tab"}, text="🧪 Science"),
             h("button.tab", {"data-tab": "dossier", "role": "tab"}, text="🗂 Files"))
    medkit_swatch = h("i.sw", {"style": "background:#8ee59e;box-shadow:0 0 6px #8ee59e"})
    guide = h("div.tab-page", {"data-page": "guide"}, h("div.legend", None,
              legend_row("human", "Lights on: humans inside"),
              legend_row("bitten", "Orange, blinking: bitten, turns next hour"),
              legend_row("zombie", "Red 🧟: zombies inside, they bite neighbours"),
              legend_row("wood", "Planks: zombies can't bite in, they hammer"),
              legend_row("danger", "Dashed: next to a zombie"),
              h("span.ev", text="📻 Random events (level 3 and 4): a crowd doubles the bite risk in one building "
                                "for an hour; a blocked road ✖ stops everyone, zombies too."),
              h("span#guide-medkit.hidden", None, medkit_swatch,
                "Syringe 💉: use a medic kit on a bitten (orange) building to save it before it turns.")))
    radio = h("div.tab-page.hidden-page", {"data-page": "radio"}, h("div#log.log"))
    files = h("div.tab-page.hidden-page", {"data-page": "dossier"},
              h("p.small-text", text="Evidence found on campus, one piece per level."), h("div#dossier.dossier"))
    science = h("div.tab-page.hidden-page", {"data-page": "science"},
                h("p.small-text", None, "The campus is a graph. Some buildings sit on many shortest paths between "
                  "others: their ", h("b", text="betweenness centrality"),
                  " is high. Barricading them early cuts the campus in pieces."),
                h("button#btn-tip.ghost", text="Show the 3 most central buildings"),
                h("button#btn-compare.ghost", text="Simulate 100 nights per strategy"),
                h("div#compare.compare"))
    return h("aside.panel", None, tonight, mission, h("div.card.tabs-card", None, tabs, guide, radio, files, science))


def overlay(ident, *children, wide=False):
    return h(f"div#{ident}.overlay.hidden", None, h("div.end-box.wide" if wide else "div.end-box", None, *children))


def overlays():
    levels = overlay("levels",
                     h("p.end-kicker", text="INPT campus · 11 p.m."),
                     h("h1.logo", text="Survive until dawn"),
                     h("p", text="Barricade buildings so the zombies cannot get in. Save enough students to win the night."),
                     h("div#level-list.level-list"), wide=True)
    lesson = overlay("lesson",
                     h("p#lesson-map.end-kicker"), h("h1#lesson-title.logo"), h("div#note.note"),
                     h("p#lesson-text.lesson-text"), h("p#lesson-goal.goal"),
                     h("p.twist-warn", text="⚠ Tonight, something will go wrong. Listen to the radio, "
                                            "and maybe keep a plank in reserve."),
                     h("button#btn-play.primary", text="Play"))
    chart = svg("svg", {"id": "chart", "viewBox": "0 0 440 200", "role": "img",
                        "aria-label": "Students alive hour by hour"})
    key = h("div.chart-key", None, *[h("span", None, h("i", {"style": f"background:{color}"}), label)
                                      for color, label in (("#5fd17a", "You"), ("#ffd36b", "Best defense found"),
                                                           ("#d0101e", "Doing nothing"))])
    debrief = h("div#debrief.debrief.hidden-page", None, h("h2", text="Dawn debrief"), chart, key,
                h("ul#moments.moments"), h("button#btn-replay.ghost", text="👁 Watch the best defense"))
    end = overlay("end",
                  h("p#end-kicker.end-kicker", text="Dawn breaks"), h("h1#end-title.logo"),
                  h("p#end-text"), h("p#end-rank.stars"), debrief,
                  h("div.actions.row", None, h("button#btn-again.ghost", text="Try again"),
                    h("button#btn-onward.primary", text="Next level")),
                  h("button#btn-close.ghost.small-btn", text="See the campus"), wide=True)
    subjects = [("1. Yasmine B. · Video-Conference Room", ""), ("2. Karim T. · Dorm 2", ""),
                ("3. Salma R. · Library", ""), ("…", "faded"), ("39. Omar L. · Lecture Halls", "")]
    subject_list = h("div.note.list", None, h("p.note-title", text="NoSleep trial · subject list"),
                     *[h(f"p.{cls}" if cls else "p", text=line) for line, cls in subjects],
                     h("p.you", None, "40. ", h("span#ending-you", text="You"), " · watching the whole campus, all night"))
    ending = overlay("ending",
                     h("p.end-kicker", text="Found in the Infirmary, under the last dose"), subject_list,
                     h("p.lesson-text", None, "You have not slept for three nights either.", h("br"),
                       "How else could you see all of them, every hour, from above?"),
                     h("h1.logo", text="The end?"),
                     h("button#btn-ending.primary", text="Back to the levels"))
    return [levels, lesson, end, ending]


def build():
    """Put every part of the interface into the page body."""
    body = document.body
    body.appendChild(header())
    body.appendChild(h("main.layout", None, board(),
                       h("div#resizer.resizer", {"title": "Drag to resize the panel"}), panel()))
    for node in overlays():
        body.appendChild(node)
