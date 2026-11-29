# Implementation Plan: Level 5 — The Cure

## Overview

Add the fifth campaign level and its medic-kit mechanic to ZombieOutbreak. All game rules go in `zombie/game.py` and `zombie/web_api.py`; the web layer (`web/game.js`, `web/style.css`, `web/sound.js`, `index.html`) only draws state and forwards player actions. Tests are written alongside each implementation step.

## Tasks

- [x] 1. Add `medkits` field to `Night` and wire it in `new_night`
  - In `zombie/game.py`, add `medkits: int = 0` to the `Night` dataclass after the `planks` field.
  - In `new_night()`, read `rules.get("medkits", 0)` and assign it to `night.medkits`, mirroring the existing `planks` line.
  - No other function changes are required in this step.
  - _Requirements: 1.1, 1.2, 1.3_

  - [x] 1.1 Write property test for medkits initialisation round-trip
    - **Property 1: medkits initialization round-trip**
    - In `tests/test_game.py`, add a `@given(st.integers(0, 20))` test that calls `new_night(small_campus(), rules={"medkits": k})` and asserts `night.medkits == k`.
    - Also add an example test that calls `new_night(small_campus())` with no `rules` key and asserts `night.medkits == 0`.
    - **Validates: Requirements 1.2, 1.3**

- [x] 2. Implement `heal(night, node)` in `zombie/game.py`
  - Write a new function `heal(night, node) -> str` after the `barricade` function.
  - Guard order (matches design spec and mirrors `barricade`):
    1. `night.over` → return `"Dawn has come."`
    2. `night.medkits == 0` → return `"No medic kits left."`
    3. `night.status[node] == ZOMBIE` → return `"Too late, the building has turned."`
    4. `night.status[node] == HUMAN` → return `"This building is not infected."`
    5. `night.status[node] == INFECTED` → set status to `HUMAN`, decrement `medkits`, return `"cured"`
  - Add a one-line docstring.
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6_

  - [x] 2.1 Write unit tests for `heal()` in `tests/test_game.py`
    - Import `heal` from `zombie.game`.
    - Five example tests, one assertion each:
      - Healing an `INFECTED` node with kits available returns `"cured"`, status becomes `HUMAN`, `medkits` decrements.
      - Healing with `medkits == 0` returns the error string and state is unchanged.
      - Healing a `ZOMBIE` node returns the correct error and state is unchanged.
      - Healing a `HUMAN` node returns the correct error and state is unchanged.
      - Healing when `night.over is True` returns the correct error and state is unchanged.
    - _Requirements: 12.1_

  - [x] 2.2 Write property test: heal never creates new zombies
    - **Property 4: heal never creates new zombies**
    - Use `@given(st.integers(0, 10**6), st.integers(0, 5), st.booleans())` for seed, medkits count, and `night.over`.
    - Build a `Night` via `new_night(small_campus(), seed=seed)`, set `night.medkits` and `night.over`, draw a node with `st.sampled_from`.
    - Assert `zombie_count(night)` does not increase after `heal(night, node)`.
    - **Validates: Requirements 2.6, 12.2**

  - [x] 2.3 Write property test: successful heal reverts status and costs one kit
    - **Property 2: Successful heal reverts status and costs one kit**
    - Use `@settings(max_examples=150)` and `@given(st.integers(0, 10**6), st.integers(1, 10))` for seed and kit count.
    - Build a `Night`, set one node to `INFECTED` and assign `night.medkits = k`, call `heal`, assert return is `"cured"`, status is `HUMAN`, and `night.medkits == k - 1`.
    - **Validates: Requirements 2.1**

  - [x] 2.4 Write property test: heal with zero kits is a no-op
    - **Property 3: Heal with zero kits is a no-op**
    - Use `@settings(max_examples=150)` and `@given(st.integers(0, 10**6))` for seed.
    - Build a `Night`, set `night.medkits = 0`, draw any node, call `heal`, assert return is `"No medic kits left."` and `night.status` is unchanged.
    - **Validates: Requirements 2.2**

- [x] 3. Add the level 5 entry to `data/levels.json`
  - Append a new JSON object after the existing `"nightmare"` entry with the exact fields from the design: `id`, `name`, `map`, `lesson`, `buildings`, `patient_zero`, `rules` (including `"medkits": 2`), `goal`, `events`.
  - The unlock logic is already handled by array order in `showLevels()`; no JavaScript change needed.
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

- [x] 4. Checkpoint — run the full test suite
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Expose `heal_building` in `zombie/web_api.py` and add `medkits` to `snapshot()`
  - In `snapshot()`, add `"medkits": NIGHT.medkits` to the dict passed to `json.dumps`, after the `"planks"` key.
  - Add a new function `heal_building(node)` that calls `game.heal(NIGHT, node)` and returns `snapshot({}, None, result)`. Add a docstring.
  - _Requirements: 4.1, 4.2, 4.3_

  - [x] 5.1 Write unit test for `heal_building` in `tests/test_web_api.py`
    - Start a night on `"the-cure"`, advance one hour so an infected building exists, call `web_api.heal_building` on it, and assert the snapshot has `"result": "cured"` and `"medkits"` matches `web_api.NIGHT.medkits`.
    - _Requirements: 4.1, 4.2, 4.3_

  - [x] 5.2 Write property test: snapshot structure round-trip
    - **Property 5: heal_building snapshot structure round-trip**
    - Seed a night on `"the-cure"` in `web_api`, call `heal_building` for each node in `web_api.NIGHT.status`, parse the JSON, and assert both `"result"` and `"medkits"` keys are present and that `"medkits"` equals `web_api.NIGHT.medkits` after the call.
    - **Validates: Requirements 4.2, 4.3**

- [x] 6. Add the HUD kits counter in `index.html`
  - Add `<div class="stat">` with label `"Kits"` and `<span id="kits" class="value wood">0</span>` after the Planks `<div class="stat">` block.
  - Add `<button id="btn-medkit" disabled>💉 Medic Kit</button>` in the Tonight card's `.actions` div, after `#btn-auto`.
  - Add the Guide tab line `<span id="guide-medkit" class="hidden">…</span>` with the syringe entry text.
  - _Requirements: 5.1, 6.1, 9.1_

- [x] 7. Add CSS for the cure animation in `web/style.css`
  - Add `.building.cured .house { animation: cure 0.8s ease-out; }` and the `@keyframes cure` block (green drop-shadow glow in then out) after the existing one-shot animation rules.
  - _Requirements: 7.1, 7.2, 7.3_

- [x] 8. Add `Sound.cure()` to `web/sound.js`
  - Add a `cure()` method to the `Sound` object: three ascending triangle-wave tones at C5 (523 Hz), G5 (784 Hz), C6 (1047 Hz), spaced 140 ms apart, using `this.tone(...)`.
  - _Requirements: 11.1, 11.2, 11.3_

- [x] 9. Wire the medic-kit UI in `web/game.js`
  - Add `game.armed = false` to the `game` object literal.
  - Add `onMedicKit()`: toggles `game.armed`, calls `render()`.
  - In `onBuildingClick(id)`: when `game.armed` is `true`, call `api.heal_building(id)`, handle the result (`"cured"` → `pulse(..., "cured")`, `Sound.cure()`, `say(...)`, exit armed; anything else → `toast(result)`, exit armed), then `render()`.
  - In `render()`:
    - Set `$("kits").textContent` from `snap.medkits`.
    - Set the medkit button's `disabled` state and opacity based on `snap.medkits > 0 && game.phase === "night"`.
    - Toggle crosshair cursor on `$("map")` when `game.armed`.
    - Update hint bar text when armed.
    - Show/hide `#guide-medkit` when `snap.medkits !== undefined && game.level.rules.medkits > 0`.
  - Hook `$("btn-medkit").onclick = onMedicKit` in the buttons section.
  - _Requirements: 5.2, 5.3, 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 8.1, 8.2, 9.2, 10.1_

- [x] 10. Final checkpoint — ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP.
- Each task references specific requirements for traceability.
- Python tasks (1–5) come first; web tasks (6–9) depend on the JSON snapshot shape `medkits` key being present.
- Existing levels 1–4 are unaffected: `rules.get("medkits", 0)` defaults to `0` and `snapshot()` will simply emit `"medkits": 0` for them.
- The `small_campus()` helper from `tests/helpers.py` is used throughout the property tests.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["2.1", "2.2", "2.3", "2.4", "3"] },
    { "id": 2, "tasks": ["4"] },
    { "id": 3, "tasks": ["5.1", "5.2"] },
    { "id": 4, "tasks": ["6", "7", "8"] },
    { "id": 5, "tasks": ["9"] },
    { "id": 6, "tasks": ["10"] }
  ]
}
```
