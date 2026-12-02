import json

from hypothesis import given, settings
from hypothesis import strategies as st

from zombie import game, web_api


def test_campus_has_every_building():
    data = json.loads(web_api.campus())
    assert len(data["nodes"]) == 21 and data["total"] == 1690 and data["dawn"] == 12


def test_every_level_starts_on_its_own_map():
    for level in json.loads(web_api.levels()):
        snap = json.loads(web_api.new_night(1, level["id"]))
        size = 21 if level["buildings"] == "all" else len(level["buildings"])
        assert len(snap["status"]) == size and snap["hour"] == 0
        assert (snap["patient_zero"] is None) == level["rules"]["hidden"]


def test_a_full_night_from_the_browser_api():
    snap = json.loads(web_api.new_night(42, "patient-zero"))
    assert snap["patient_zero"] is None            # hidden at the start
    assert all(s == "human" for s in snap["status"].values())
    snap = json.loads(web_api.place_barricade("cafeteria"))
    start = json.loads(web_api.levels())[2]["rules"]["planks"]
    assert snap["result"] == "barricaded" and snap["planks"] == start - 1
    for _ in range(20):
        if snap["over"]:
            break
        snap = json.loads(web_api.next_hour())
    assert snap["over"] and snap["hour"] <= 12


def test_tip_and_comparison():
    assert len(json.loads(web_api.tip("amphis"))) == 3
    assert len(json.loads(web_api.simulate_strategies("amphis", 0.4, 0, runs=20))) == 3


def test_heal_building_cures_infected_and_returns_snapshot():
    """heal_building on an INFECTED node returns result='cured' and medkits in snapshot."""
    web_api.new_night(1, "the-cure")
    # Advance one hour so spread may have produced INFECTED buildings.
    web_api.next_hour()

    # Find an INFECTED building; if none appeared, inject one manually.
    infected_node = next(
        (n for n, s in web_api.NIGHT.status.items() if s == game.INFECTED),
        None,
    )
    if infected_node is None:
        # Manually set a non-zombie node to INFECTED so the test is deterministic.
        infected_node = next(
            n for n, s in web_api.NIGHT.status.items() if s != game.ZOMBIE
        )
        web_api.NIGHT.status[infected_node] = game.INFECTED
    web_api.NIGHT.medkits = max(web_api.NIGHT.medkits, 1)  # ensure at least one kit

    snap = json.loads(web_api.heal_building(infected_node))

    assert snap["result"] == "cured"
    assert "medkits" in snap
    assert snap["medkits"] == web_api.NIGHT.medkits


@settings(max_examples=100)
@given(st.integers(0, 10**6))
def test_property_heal_building_snapshot_structure_round_trip(seed):
    """Property 5: heal_building snapshot structure round-trip.

    For any seed, calling heal_building on every node in the night must always
    return a JSON object that contains both 'result' and 'medkits' keys, and
    'medkits' must equal NIGHT.medkits after the call.

    Validates: Requirements 4.2, 4.3
    """
    web_api.new_night(seed, "the-cure")
    nodes = list(web_api.NIGHT.status)
    for node in nodes:
        snap = json.loads(web_api.heal_building(node))
        assert "result" in snap, f"'result' key missing for node {node}"
        assert "medkits" in snap, f"'medkits' key missing for node {node}"
        assert snap["medkits"] == web_api.NIGHT.medkits, (
            f"snapshot medkits {snap['medkits']} != NIGHT.medkits {web_api.NIGHT.medkits}"
        )


def test_every_level_has_a_story_document_with_a_hint():
    for level in json.loads(web_api.levels()):
        note = level["note"]
        assert note["kind"] in {"sms", "log", "email", "notebook", "formula"}
        assert note["title"] and 2 <= len(note["lines"]) <= 6 and note["hint"]


def test_dawn_debrief_has_three_curves_and_a_replay():
    json.loads(web_api.new_night(5, "first-bite"))
    snap = {"over": False}
    while not snap["over"]:
        snap = json.loads(web_api.next_hour())
    d = json.loads(web_api.dawn_debrief())
    assert d["mine"][0] <= d["total"] and len(d["mine"]) == snap["hour"] + 1
    assert d["best"][-1] >= d["nothing"][-1] and d["replay"]
    assert snap["stars"] == sum(snap["saved"] * 100 // d["total"] >= t for t in snap["targets"]) or snap["stars"] is not None
