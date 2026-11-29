import networkx as nx
from hypothesis import given, settings
from hypothesis import strategies as st

from tests.helpers import small_campus
from zombie.campus import load_campus
from zombie.game import (DAWN, HUMAN, INFECTED, ZOMBIE, barricade, new_night, play_hour,
                         saved, visible_status)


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
