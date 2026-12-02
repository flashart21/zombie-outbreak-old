from hypothesis import given
from hypothesis import strategies as st

from zombie import debrief, game
from zombie.campus import load_campus
import json

GRAPH = load_campus("data/campus.json")
LEVELS = {level["id"]: level for level in json.load(open("data/levels.json"))}


def test_best_defense_beats_doing_nothing():
    level = LEVELS["patient-zero"]
    result = debrief.best_defense(GRAPH, level, "amphis", seed=1, runs=6)
    assert result["best"][-1] > result["nothing"][-1]
    assert result["policy"] in debrief.POLICIES
    assert result["replay"][0]["hour"] == 0 and result["replay"][-1]["hour"] >= 1


def test_curves_start_with_everyone_but_patient_zero_alive():
    level = LEVELS["first-bite"]
    graph = GRAPH.subgraph(level["buildings"]).copy()
    curve, _ = debrief.run(graph, level, 3, "visio", key="students")
    total = sum(graph.nodes[n]["students"] for n in graph)
    assert curve[0] == total - graph.nodes["visio"]["students"] and all(0 <= c <= total for c in curve)


def test_key_moments_name_the_worst_hours():
    history = [{"hour": 1, "turned": [], "barricades": {}, "lost": 0},
               {"hour": 2, "turned": ["amphis"], "barricades": {}, "lost": 200},
               {"hour": 3, "turned": ["kiosque"], "barricades": {"kiosque": 1}, "lost": 15}]
    lines = debrief.key_moments(history, GRAPH.nodes)
    assert lines[0].startswith("Hour 2: Lecture Halls fell, 200 students lost.")
    assert "None of them had a barricade" in lines[0] and len(lines) == 2


@given(st.integers(0, 100), st.integers(0, 100), st.integers(0, 100))
def test_stars_grow_with_the_score(percent, goal, best):
    one, two, three = debrief.targets(goal, best)
    assert one < two < three or three == 100
    assert debrief.stars(percent, goal, best) <= debrief.stars(min(100, percent + 10), goal, best)
    assert debrief.stars(goal - 1, goal, best) == 0 if goal > 0 else True
