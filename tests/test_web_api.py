import json

from zombie import web_api


def test_campus_has_every_building():
    data = json.loads(web_api.campus())
    assert len(data["nodes"]) == 21 and data["total"] == 1690


def test_a_full_night_from_the_browser_api():
    start = json.loads(web_api.patient_zero(42))
    snap = json.loads(web_api.start(start, 0.5, [], 42))
    assert snap["state"][start] == "zombie"
    for _ in range(200):
        if snap["over"]:
            break
        snap = json.loads(web_api.next_turn())
    assert snap["over"]


def test_tip_and_comparison():
    assert len(json.loads(web_api.tip("amphis"))) == 3
    results = json.loads(web_api.simulate_strategies("amphis", 0.4, 0, runs=20))
    assert len(results) == 3
