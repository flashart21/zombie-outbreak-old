import json

from zombie import web_api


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
    assert snap["result"] == "barricaded" and snap["planks"] == 2
    for _ in range(20):
        if snap["over"]:
            break
        snap = json.loads(web_api.next_hour())
    assert snap["over"] and snap["hour"] <= 12


def test_tip_and_comparison():
    assert len(json.loads(web_api.tip("amphis"))) == 3
    assert len(json.loads(web_api.simulate_strategies("amphis", 0.4, 0, runs=20))) == 3
