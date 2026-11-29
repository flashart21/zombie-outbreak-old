# Requirements Document

## Introduction

Level 5 — "The Cure" — adds a fifth campaign level to ZombieOutbreak. It introduces one new mechanic: **medic kits**. A medic kit lets the player cure a building that has been bitten but has not yet turned (status `INFECTED`), reverting it to `HUMAN` and preventing the spread. The level uses the whole campus map, starts with a hidden patient zero, and runs for 10 hours. The win condition is keeping at least 45 % of students human at dawn.

All game rules live in `zombie/`. The web layer (`web/`) only draws state and forwards player actions to Python through `zombie/web_api.py`. Every new Python function has a unit test and, where behaviour varies meaningfully with inputs, a Hypothesis property test.

---

## Glossary

- **Game**: the Python module `zombie/game.py`; owns all spread and cure rules.
- **Night**: the `Night` dataclass in `zombie/game.py`; holds the full state of one campaign level run.
- **Web_API**: the module `zombie/web_api.py`; the only bridge between Python and JavaScript.
- **Snapshot**: a JSON object returned by `Web_API` that describes the full visible state after each action.
- **HUMAN**: building status — no zombies, students are safe.
- **INFECTED**: building status — bitten last hour, will turn to ZOMBIE next hour unless cured.
- **ZOMBIE**: building status — zombies inside, they bite neighbours.
- **Medic_Kit**: a consumable item the player holds. One kit cures one INFECTED building.
- **Cure**: the action of spending one Medic_Kit on an INFECTED building, reverting its status to HUMAN.
- **Player**: the human operating the browser.
- **Guide_Tab**: the in-game reference tab showing one line per mechanic.
- **Radio_Log**: the in-game radio broadcast log in the Radio tab.
- **HUD**: the top bar of the browser UI showing survivors, clock, planks, and (new) kits.
- **Lesson_Card**: the overlay shown before a level begins, displaying the `lesson` field.

---

## Requirements

### Requirement 1: Medic Kit Rule in the Night State

**User Story:** As a player, I want medic kits tracked in the game state, so that the game knows how many cures I have left.

#### Acceptance Criteria

1. THE Game SHALL add a `medkits` integer field to the `Night` dataclass, defaulting to `0`.
2. WHEN `new_night` is called with a `rules` dict that contains a `"medkits"` key, THE Game SHALL initialise `Night.medkits` to that value.
3. WHEN `new_night` is called with a `rules` dict that does not contain a `"medkits"` key, THE Game SHALL initialise `Night.medkits` to `0`.

---

### Requirement 2: The `heal()` Function

**User Story:** As a player, I want to cure a bitten building before it turns, so that I can reverse the spread at a cost.

#### Acceptance Criteria

1. WHEN `heal(night, node)` is called and `night.status[node]` equals `INFECTED`, THE Game SHALL set `night.status[node]` to `HUMAN`, decrement `night.medkits` by one, and return `"cured"`.
2. WHEN `heal(night, node)` is called and `night.medkits` equals `0`, THE Game SHALL return `"No medic kits left."` without changing any state.
3. WHEN `heal(night, node)` is called and `night.status[node]` equals `ZOMBIE`, THE Game SHALL return `"Too late, the building has turned."` without changing any state.
4. WHEN `heal(night, node)` is called and `night.status[node]` equals `HUMAN`, THE Game SHALL return `"This building is not infected."` without changing any state.
5. WHEN `heal(night, node)` is called and `night.over` is `True`, THE Game SHALL return `"Dawn has come."` without changing any state.
6. FOR ALL valid `Night` objects and node identifiers, calling `heal` SHALL never cause the number of `ZOMBIE` buildings to increase.

---

### Requirement 3: Level 5 Data Entry

**User Story:** As a player, I want to unlock and play a fifth campaign level, so that I have a new challenge after completing the first four.

#### Acceptance Criteria

1. THE `data/levels.json` file SHALL contain an entry with `"id": "the-cure"`, `"name": "5. The Cure"`, `"map": "The whole campus"`, `"buildings": "all"`, and `"patient_zero": null`.
2. THE level entry SHALL contain a `"lesson"` field holding exactly one sentence that names the medic-kit mechanic.
3. THE level entry SHALL contain `"rules"` with `"medkits": 2`, `"hidden": true`, `"dawn": 10`, and `"goal": 45`.
4. THE level entry SHALL contain `"events": true` so that random events are active.
5. WHEN a player completes level 4 (id `"nightmare"`) with at least one star, THE Web_API SHALL make level 5 available to start (the existing unlock-by-previous-stars rule applies automatically).

---

### Requirement 4: Web API — `heal_building` Endpoint

**User Story:** As a web client, I want a `heal_building(node)` call in the Web API, so that JavaScript can tell Python to cure a building and get back the updated snapshot.

#### Acceptance Criteria

1. THE Web_API SHALL expose a `heal_building(node)` function that calls `game.heal(NIGHT, node)` and returns a Snapshot JSON string.
2. THE Snapshot returned by `heal_building` SHALL include a `"result"` key whose value is the string returned by `game.heal`.
3. WHEN `heal_building` is called, THE Web_API SHALL include the current `Night.medkits` count in the Snapshot under the key `"medkits"`.

---

### Requirement 5: HUD — Medic Kits Counter

**User Story:** As a player, I want to see my remaining medic kits in the HUD, so that I can plan when to use them.

#### Acceptance Criteria

1. THE HUD SHALL display a medic-kit count using the label `"Kits"` and a syringe emoji (`💉`) adjacent to the existing Planks counter.
2. WHILE `Night.medkits` equals `0`, THE HUD SHALL show the kit count as `0` with reduced opacity to signal unavailability.
3. WHEN `Night.medkits` changes, THE HUD SHALL update the kit count without a page reload.

---

### Requirement 6: Medic Kit Button and Armed State

**User Story:** As a player, I want a "Medic Kit" button that arms my next map click as a cure action, so that I cannot accidentally cure a building.

#### Acceptance Criteria

1. THE Tonight card SHALL contain a "💉 Medic Kit" button that is enabled only while `Night.medkits` is greater than `0` and the game phase is `"night"`.
2. WHEN the Player clicks the "💉 Medic Kit" button, THE UI SHALL enter an **armed** state; the cursor over the map SHALL change to a crosshair, and the hint bar SHALL display `"Click a bitten (orange) building to cure it"`.
3. WHILE the UI is armed, WHEN the Player clicks a building on the map, THE UI SHALL call `Web_API.heal_building(node)` instead of `Web_API.place_barricade(node)`.
4. WHILE the UI is armed, WHEN the Player clicks the "💉 Medic Kit" button again, THE UI SHALL exit the armed state without consuming a kit.
5. WHEN `heal_building` returns `"cured"`, THE UI SHALL exit the armed state and re-render the map.
6. IF `heal_building` returns any value other than `"cured"`, THE UI SHALL exit the armed state and display the returned message in the toast.

---

### Requirement 7: Green Flash Animation on Cure

**User Story:** As a player, I want a green flash on a cured building, so that the cure action has clear visual feedback.

#### Acceptance Criteria

1. WHEN `heal_building` returns `"cured"`, THE UI SHALL apply a `"cured"` CSS animation to the building's SVG group.
2. THE `"cured"` animation SHALL briefly flash the building body green (colour `#8ee59e`) and fade back to the normal HUMAN style within 800 ms.
3. THE `"cured"` animation SHALL be distinct from the existing `"bitten"`, `"turning"`, and `"nailed"` animations.

---

### Requirement 8: Radio Broadcast on Cure

**User Story:** As a player, I want a radio broadcast message when a kit is used, so that every mechanic has a flavour line.

#### Acceptance Criteria

1. WHEN `heal_building` returns `"cured"`, THE UI SHALL prepend a message to the Radio_Log in the format `"💉 Cure administered at the {building name}. It's holding!"` using the `good` CSS class.
2. THE Radio_Log entry SHALL be visible in the Radio tab and also appear in the current hour's report panel under the map.

---

### Requirement 9: Guide Tab Entry

**User Story:** As a player, I want one reference line about medic kits in the Guide tab, so that I can look up the mechanic without leaving the page.

#### Acceptance Criteria

1. THE Guide_Tab SHALL contain exactly one line describing the medic-kit mechanic, using the syringe icon (`💉`) and the phrasing: `"Syringe 💉: use a medic kit on a bitten (orange) building to save it before it turns."`.
2. THE Guide_Tab entry SHALL be visible only when the current level has `rules.medkits > 0`.

---

### Requirement 10: Lesson Card for Level 5

**User Story:** As a player, I want the Lesson card shown at the start of level 5 to explain the medic-kit rule, so that I learn the mechanic before the first hour begins.

#### Acceptance Criteria

1. WHEN the Player starts level 5, THE Lesson_Card SHALL display the level's `"lesson"` field text before the first hour begins.
2. THE lesson text SHALL name the medic-kit mechanic in one sentence (e.g. "New rule: a bitten building blinks orange before it turns — use a medic kit to cure it.").

---

### Requirement 11: Audio Feedback on Cure

**User Story:** As a player, I want a synthesised sound when a cure is applied, so that the action feels impactful without audio files.

#### Acceptance Criteria

1. WHEN `heal_building` returns `"cured"`, THE UI SHALL play a synthesised sound using the Web Audio API.
2. THE cure sound SHALL be distinct from the existing barricade (`Sound.hammer()`), bite (`Sound.bite()`), and plank (`Sound.plank()`) sounds.
3. THE cure sound SHALL be suppressed when `Sound.muted` is `true`.

---

### Requirement 12: Tests for `heal()`

**User Story:** As a developer, I want unit tests and a Hypothesis property for `heal()`, so that the function's correctness is verified automatically.

#### Acceptance Criteria

1. THE `tests/test_game.py` file SHALL contain unit tests covering: healing an INFECTED building succeeds; healing with zero kits fails; healing a ZOMBIE building fails; healing a HUMAN building fails; healing after dawn fails.
2. THE `tests/test_game.py` file SHALL contain a Hypothesis property test asserting that for any valid `Night`, calling `heal` on any node never increases the count of ZOMBIE buildings.
3. WHEN `pytest` is run, THE test suite SHALL pass with no errors or failures.
