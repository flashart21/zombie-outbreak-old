import networkx as nx
from hypothesis import given, settings
from hypothesis import strategies as st

from zombie import game
from tests.helpers import small_campus
from zombie.campus import load_campus
from zombie.game import (DAWN, HUMAN, INFECTED, ZOMBIE, barricade, heal, new_night,
                         play_hour, saved, visible_status)


def test_patient_zero_is_hidden_then_turns():
    night = new_night(small_campus(), seed=1, patient_zero="a0")
    assert visible_status(night)["a0"] == HUMAN
    report = play_hour(night)
    assert report["turned"] == ["a0"] and night.status["a0"] == ZOMBIE


def test_barricade_costs_a_plank_and_can_be_reinforced_next_hour():
    night = new_night(small_campus(), seed=1, patient_zero="a0")
    planks = night.planks
    assert barricade(night, "a3") == "barricaded"
    play_hour(night)
    planks_now = night.planks
    assert barricade(night, "a3") == "reinforced"
    assert night.planks == planks_now - 1 and night.barricades["a3"] == night.rules["strength"] + 1


def test_second_click_in_the_same_hour_undoes_for_free():
    night = new_night(small_campus(), seed=1, patient_zero="a0")
    planks = night.planks
    assert barricade(night, "a2") == "barricaded"
    assert barricade(night, "a2") == "removed"
    assert night.planks == planks and "a2" not in night.barricades
    barricade(night, "a3")
    play_hour(night)
    barricade(night, "a3")                     # reinforce
    assert barricade(night, "a3") == "removed"  # undo the reinforcement only
    assert night.barricades["a3"] == night.rules["strength"]


def test_no_planks_no_barricade():
    night = new_night(small_campus(), seed=1, patient_zero="a0")
    night.planks = 0
    assert "No planks" in barricade(night, "a2") and "a2" not in night.barricades


def test_strong_barricade_protects_the_line():
    night = new_night(small_campus(5), seed=3, patient_zero="a0")
    barricade(night, "a1")
    night.barricades["a1"] = 1000                     # unbreakable for this test
    while not night.over:
        play_hour(night)
    assert night.status["a1"] == HUMAN and saved(night) == 40


def test_dawn_ends_the_night():
    graph = load_campus("data/campus.json")
    night = new_night(graph, seed=5, difficulty="easy")
    while not night.over:
        play_hour(night)
    assert night.hour <= DAWN
    assert INFECTED not in night.status.values()      # infected buildings are lost at dawn


@settings(max_examples=150)
@given(st.integers(0, 10**6), st.sampled_from(["easy", "normal", "nightmare"]))
def test_night_properties(seed, difficulty):
    graph = load_campus("data/campus.json")
    night = new_night(graph, seed=seed, difficulty=difficulty)
    zombies_before = 0
    while not night.over:
        play_hour(night)
        zombies = sum(1 for s in night.status.values() if s == ZOMBIE)
        assert zombies >= zombies_before               # zombies never heal
        assert all(v > 0 for v in night.barricades.values())
        assert night.planks >= 0
        zombies_before = zombies
    again = new_night(graph, seed=seed, difficulty=difficulty)
    while not again.over:
        play_hour(again)
    assert again.status == night.status               # same seed, same night


def test_level_rules_visible_start_short_night_unbreakable():
    rules = {"hidden": False, "dawn": 3, "break_chance": 0, "strength": 1}
    night = new_night(small_campus(), seed=1, patient_zero="a0", rules=rules)
    assert visible_status(night)["a0"] == ZOMBIE
    barricade(night, "a1")
    while not night.over:
        play_hour(night)
    assert night.hour <= 3 and night.barricades["a1"] == 1 and night.status["a1"] == HUMAN


# --- stars() ---

from zombie.game import stars


def test_stars_below_goal():
    assert stars(49, 50) == 0


def test_stars_at_goal():
    assert stars(50, 50) == 1


def test_stars_at_goal_plus_15():
    assert stars(65, 50) == 2


def test_stars_at_goal_plus_30():
    assert stars(80, 50) == 3


def test_stars_well_above_goal():
    assert stars(100, 50) == 3


def test_stars_just_below_each_threshold():
    # one below each boundary
    assert stars(49, 50) == 0
    assert stars(64, 50) == 1
    assert stars(79, 50) == 2


@given(
    percent=st.floats(0, 100, allow_nan=False, allow_infinity=False),
    goal=st.floats(0, 70, allow_nan=False, allow_infinity=False),
    delta=st.floats(0, 100, allow_nan=False, allow_infinity=False),
)
def test_stars_never_decreases(percent, goal, delta):
    """Validates: Requirement 9.1 — stars must be monotone in percent_saved."""
    assert stars(percent + delta, goal) >= stars(percent, goal)


# --- medkits initialisation (Requirement 1.2, 1.3) ---

def test_medkits_default_to_zero():
    """new_night with no rules key sets medkits to 0."""
    night = new_night(small_campus())
    assert night.medkits == 0


@settings(max_examples=150)
@given(st.integers(0, 20))
def test_medkits_init_round_trip(k):
    """Property 1: medkits initialization round-trip.

    Validates: Requirements 1.2, 1.3
    """
    night = new_night(small_campus(), rules={"medkits": k})
    assert night.medkits == k


# --- heal() unit tests (Requirements 2.1–2.5, 12.1) ---

def test_heal_infected_building_succeeds():
    """Healing an INFECTED node with kits available returns 'cured', changes status to HUMAN, decrements medkits."""
    night = new_night(small_campus(), rules={"medkits": 2})
    node = "a1"
    night.status[node] = INFECTED
    result = heal(night, node)
    assert result == "cured"
    assert night.status[node] == HUMAN
    assert night.medkits == 1


def test_heal_no_kits_returns_error_and_state_unchanged():
    """Healing with medkits == 0 returns the error string and leaves state untouched."""
    night = new_night(small_campus(), rules={"medkits": 0})
    node = "a1"
    night.status[node] = INFECTED
    before_status = dict(night.status)
    result = heal(night, node)
    assert result == "No medic kits left."
    assert night.status == before_status
    assert night.medkits == 0


def test_heal_zombie_building_returns_error_and_state_unchanged():
    """Healing a ZOMBIE node returns the correct error and leaves state untouched."""
    night = new_night(small_campus(), rules={"medkits": 3})
    node = "a1"
    night.status[node] = ZOMBIE
    before_status = dict(night.status)
    result = heal(night, node)
    assert result == "Too late, the building has turned."
    assert night.status == before_status
    assert night.medkits == 3


def test_heal_human_building_returns_error_and_state_unchanged():
    """Healing a HUMAN node returns the correct error and leaves state untouched."""
    night = new_night(small_campus(), rules={"medkits": 1})
    node = "a2"
    # a2 starts as HUMAN (only patient zero is INFECTED/ZOMBIE at start)
    assert night.status[node] == HUMAN
    before_status = dict(night.status)
    result = heal(night, node)
    assert result == "This building is not infected."
    assert night.status == before_status
    assert night.medkits == 1


def test_heal_after_dawn_returns_error_and_state_unchanged():
    """Healing after night.over is True returns 'Dawn has come.' and leaves state untouched."""
    night = new_night(small_campus(), rules={"medkits": 2})
    night.over = True
    node = "a1"
    night.status[node] = INFECTED
    before_status = dict(night.status)
    result = heal(night, node)
    assert result == "Dawn has come."
    assert night.status == before_status
    assert night.medkits == 2


# --- Property 2: Successful heal reverts status and costs one kit (Requirement 2.1) ---

@settings(max_examples=150)
@given(
    seed=st.integers(0, 10**6),
    k=st.integers(1, 10),
)
def test_heal_reverts_infected_and_costs_one_kit(seed, k):
    """Property 2: Successful heal reverts status and costs one kit.

    For any Night with medkits >= 1 and a visibly INFECTED node, heal must
    return 'cured', set the node back to HUMAN, and decrement medkits by 1.

    Validates: Requirements 2.1

    Note: hour is set to 1 so the hidden-patient-zero window (hour == 0) is
    already past.  At hour >= 1, every INFECTED node is visible as infected
    and is therefore a valid target for the medic kit.
    """
    night = new_night(small_campus(), seed=seed)
    night.over = False
    night.medkits = k
    night.hour = 1  # end the hour-0 hiding window before we heal

    # Pick the first node from the status map and force it to INFECTED.
    node = sorted(night.status)[0]
    night.status[node] = INFECTED

    result = heal(night, node)

    assert result == "cured"
    assert night.status[node] == HUMAN
    assert night.medkits == k - 1


# --- Property 3: Heal with zero kits is a no-op (Requirement 2.2) ---

@settings(max_examples=150)
@given(seed=st.integers(0, 10**6))
def test_heal_zero_kits_is_noop(seed):
    """Property 3: Heal with zero kits is a no-op.

    For any Night with medkits == 0 and any node, heal must return
    'No medic kits left.' and leave night.status and night.medkits unchanged.

    Validates: Requirements 2.2
    """
    night = new_night(small_campus(), seed=seed)
    night.medkits = 0

    for node in sorted(night.status):
        status_before = dict(night.status)
        result = heal(night, node)
        assert result == "No medic kits left."
        assert night.status == status_before
        assert night.medkits == 0


# --- Property 4: heal never creates new zombies (Requirements 2.6, 12.2) ---

def _zombie_count(night) -> int:
    """Return the number of buildings with ZOMBIE status."""
    return sum(1 for s in night.status.values() if s == ZOMBIE)


@settings(max_examples=150)
@given(
    seed=st.integers(0, 10**6),
    medkits=st.integers(0, 5),
    over=st.booleans(),
)
def test_heal_never_creates_new_zombies(seed, medkits, over):
    """Property 4: heal never creates new zombies.

    For any Night configuration and any node, calling heal must not
    increase the ZOMBIE building count.

    Validates: Requirements 2.6, 12.2
    """
    night = new_night(small_campus(), seed=seed)
    night.medkits = medkits
    night.over = over

    # Pick a node from the night's status map; skip if the graph is empty.
    nodes = sorted(night.status)
    for node in nodes:
        zombies_before = _zombie_count(night)
        heal(night, node)
        assert _zombie_count(night) <= zombies_before, (
            f"heal({node!r}) increased zombie count from "
            f"{zombies_before} to {_zombie_count(night)}"
        )


# --- Regression test: Bug 2 – heal must not work on hidden patient zero at hour 0 ---

def test_heal_hidden_patient_zero_is_refused():
    """Regression for Bug 2: heal must reject a building that is visibly HUMAN.

    At hour 0, patient zero is INFECTED in reality but shown as HUMAN by
    visible_status (the hidden mechanic). The player cannot see it as infected,
    so a medic-kit action on it must be refused — it must not silently cure the
    hidden building or reveal its location.
    """
    night = new_night(small_campus(), seed=0, patient_zero="a0",
                      rules={"medkits": 3, "hidden": True})

    # Confirm the prerequisite: hour 0, patient zero is INFECTED but looks HUMAN.
    assert night.hour == 0
    assert night.status["a0"] == INFECTED
    assert visible_status(night)["a0"] == HUMAN

    before_status = dict(night.status)
    result = heal(night, "a0")

    assert result == "This building is not infected.", (
        f"Expected refusal for hidden patient zero, got {result!r}"
    )
    assert night.status == before_status, "heal must not change status of hidden patient zero"
    assert night.medkits == 3, "medkit must not be consumed when heal is refused"


# ---------- Level twists (scripted surprises) ----------

def _twist_night(**rules):
    night = game.new_night(small_campus(), seed=1, patient_zero="a0",
                           rules={"hidden": False, "dawn": 8, **rules})
    return night


def test_outbreak_twist_bites_a_building_away_from_the_zombies():
    night = _twist_night()
    twist = game.apply_twist(night, {"type": "outbreak", "text": "{node}"})
    assert len(twist["nodes"]) == 1
    node = twist["nodes"][0]
    assert night.status[node] == game.INFECTED
    assert node not in night.graph.neighbors("a0")


def test_open_door_twist_removes_one_barricade():
    night = _twist_night()
    game.barricade(night, "a1")
    twist = game.apply_twist(night, {"type": "open_door", "text": "{node}"})
    assert twist["nodes"] == ["a1"] and "a1" not in night.barricades


def test_cover_up_twist_hides_bites_for_a_while():
    night = _twist_night()
    game.apply_twist(night, {"type": "cover_up", "length": 2, "text": "x"})
    night.status["a1"] = game.INFECTED
    assert game.visible_status(night)["a1"] == game.HUMAN
    night.hour += 2
    assert game.visible_status(night)["a1"] == game.INFECTED


def test_blackout_twist_weakens_every_barricade():
    night = _twist_night(strength=2)
    game.barricade(night, "a1")
    game.barricade(night, "a2")
    night.barricades["a2"] = 1
    twist = game.apply_twist(night, {"type": "blackout", "text": "{node}"})
    assert night.barricades == {"a1": 1} and twist["nodes"] == ["a2"]


def test_hunted_building_loses_the_kits_when_it_falls():
    night = _twist_night(medkits=2)
    game.apply_twist(night, {"type": "hunt", "node": "a1", "text": "{node}"})
    night.status["a1"] = game.INFECTED
    report = game.play_hour(night)
    assert night.status["a1"] == game.ZOMBIE and night.medkits == 0 and report["kits_lost"]


def test_every_level_twist_happens_once_at_its_hour():
    import json
    for level in json.load(open("data/levels.json")):
        assert {"hour", "type", "text", "warning"} <= set(level["twist"])
        assert 1 <= level["twist"]["hour"] < level["rules"]["dawn"]
