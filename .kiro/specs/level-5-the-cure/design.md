# Design Document — Level 5: The Cure

## Overview

"5. The Cure" is the fifth campaign level in ZombieOutbreak. It introduces a single new mechanic — **medic kits** — that lets the player cure an `INFECTED` building before it turns into a zombie building. The level plays on the full campus map with a hidden patient zero and runs for 10 hours (shorter than the existing "Nightmare" level), with a goal of keeping at least 45 % of students human at dawn.

The design follows the existing project pattern exactly:

- All rules live in `zombie/game.py` and `zombie/web_api.py` (Python).
- `web/game.js` and `web/style.css` only draw state and handle clicks.
- `data/levels.json` holds the level data entry.
- `tests/test_game.py` holds all unit and property tests.

The only new Python function is `heal()`. Everything else is an incremental addition to existing data structures or existing JavaScript rendering logic.

---

## Architecture

The feature touches four layers, all of which already exist. No new files are created.

```mermaid
flowchart TD
    Player["Player (browser click)"] -->|"💉 Medic Kit button, then building click"| JS["web/game.js\n(armed-state logic)"]
    JS -->|"api.heal_building(node)"| WebAPI["zombie/web_api.py\nheal_building()"]
    WebAPI -->|"game.heal(NIGHT, node)"| Game["zombie/game.py\nheal()"]
    Game -->|"mutates Night.status, Night.medkits"| Night["Night dataclass\n(status, medkits, barricades, …)"]
    WebAPI -->|"snapshot() JSON"| JS
    JS -->|"render() + 'cured' CSS class + Sound.cure()"| SVG["SVG map / HUD / Radio log"]
    LevelsJSON["data/levels.json\n(the-cure entry)"] -->|"loaded at startup"| WebAPI
```

The new data flow is: player arms the medic-kit mode, clicks a building, JavaScript calls `heal_building`, Python mutates state and returns a snapshot, JavaScript re-renders.

---

## Components and Interfaces

### 1. `zombie/game.py` — `Night` dataclass

**Change:** Add one field.

```python
@dataclass
class Night:
    ...
    medkits: int = 0   # number of medic kits the player holds
```

The field defaults to `0`. `new_night()` reads `rules.get("medkits", 0)` and assigns it, exactly as it already does for `planks`.

---

### 2. `zombie/game.py` — `heal(night, node)` function

New pure function. Guards fire in order so the most specific error is returned first.

```
heal(night, node) -> str
```

| Precondition | Return value | Side effect |
|---|---|---|
| `night.over` is `True` | `"Dawn has come."` | none |
| `night.medkits == 0` | `"No medic kits left."` | none |
| `night.status[node] == ZOMBIE` | `"Too late, the building has turned."` | none |
| `night.status[node] == HUMAN` | `"This building is not infected."` | none |
| `night.status[node] == INFECTED` | `"cured"` | `status[node] = HUMAN`, `medkits -= 1` |

The order matters: checking `night.over` first mirrors the same guard already in `barricade()`. Checking `medkits == 0` before the status guards means the player always gets the kit-availability message, which is the actionable information.

---

### 3. `zombie/web_api.py` — `heal_building(node)` function

New bridge function. Calls `game.heal`, then delegates to the existing `snapshot()` helper.

```python
def heal_building(node):
    result = game.heal(NIGHT, node)
    return snapshot({}, None, result)
```

`snapshot()` already accepts a `result` argument and places it in the JSON under `"result"`. The only addition is that `snapshot()` must also emit `"medkits"` — the current `Night.medkits` count — so the HUD can update without a full reload. This is added as one line to `snapshot()`.

**Snapshot additions (diff to existing keys):**

| New key | Type | Value |
|---|---|---|
| `"medkits"` | `int` | `NIGHT.medkits` |

The `"result"` key is already emitted for `place_barricade`; it is reused unchanged for `heal_building`.

---

### 4. `data/levels.json` — level 5 entry

New JSON object appended after the existing `"nightmare"` entry. The unlock rule (complete the previous level with ≥ 1 star) is enforced automatically by `showLevels()` in `game.js` using array order; no JavaScript change is needed.

```json
{
  "id": "the-cure",
  "name": "5. The Cure",
  "map": "The whole campus",
  "lesson": "New rule: a bitten building blinks orange before it turns — use a medic kit (💉) to cure it and save those students.",
  "buildings": "all",
  "patient_zero": null,
  "rules": {
    "p": 0.45,
    "strength": 3,
    "planks": 3,
    "plank_every": 2,
    "medkits": 2,
    "hidden": true,
    "dawn": 10
  },
  "goal": 45,
  "events": true
}
```

The `"p"` value of `0.45` matches "normal" difficulty; with only 10 hours the level is challenging without being as punishing as "Nightmare".

---

### 5. `web/game.js` — armed-state logic

**New state variable:**

```js
game.armed = false;   // true while the medic-kit button is active
```

**`onBuildingClick(id)` change:** when `game.armed` is `true`, call `api.heal_building(id)` instead of `api.place_barricade(id)`, then exit the armed state.

**New `onMedicKit()` handler:**

```js
function onMedicKit() {
    game.armed = !game.armed;
    render();   // updates button style and hint bar
}
```

**`render()` additions:**
- Enable/disable and highlight the `#btn-medkit` button based on `snap.medkits > 0 && game.phase === "night"`.
- Update `#kits` text with `snap.medkits`.
- Set `$("map").style.cursor` to `"crosshair"` when armed, `""` otherwise.
- Set the hint bar to `"Click a bitten (orange) building to cure it"` when armed.
- When `result === "cured"`: call `pulse(byId[id], "cured")`, call `Sound.cure()`, and call `say(...)` with the radio message.

---

### 6. `web/style.css` — cure animation

```css
.building.cured .house { animation: cure 0.8s ease-out; }
@keyframes cure {
  0%   { filter: drop-shadow(0 0 0 #8ee59e); }
  30%  { filter: drop-shadow(0 0 12px #8ee59e); }
  100% { filter: drop-shadow(0 0 0 #8ee59e); }
}
.building.cured .body { stroke: var(--green); stroke-width: 3; }
```

This animation is strictly additive: it fades a green glow in and out in 800 ms. It does not change `fill` permanently (the building keeps its `human` colour after the class is removed). It is distinct from `bitten` (jolt translation), `turning` (scale + rotate), and `nailed` (scale only).

---

### 7. `web/sound.js` — `Sound.cure()`

```js
cure() {
    // A rising chime: two triangle tones climbing to signal success.
    this.tone(523, 0.18, "triangle", 0.14);
    this.tone(784, 0.22, "triangle", 0.12, null, 0.14);
    this.tone(1047, 0.30, "triangle", 0.10, null, 0.28);
}
```

Three ascending triangle-wave tones at C5, G5, C6 spaced 140 ms apart. This is distinct from: `hammer()` (noise bursts), `plank()` (triangle tones but descending and fast), `bite()` (noise + square), and `win()` (four tones but lower and slower). The rising arpeggio evokes a "saved" action without breaking the horror tone.

---

### 8. `index.html` — HUD and button additions

**HUD:** add one `<div class="stat">` after the Planks counter:

```html
<div class="stat">
  <span class="label">Kits</span>
  <span id="kits" class="value wood">0</span>
</div>
```

**Tonight card actions:** add one button after `#btn-auto`:

```html
<button id="btn-medkit" disabled>💉 Medic Kit</button>
```

The button is hidden via `display:none` when the current level has `rules.medkits === 0` (no-kit levels). JavaScript handles this in `render()` by checking `snap.medkits !== undefined`.

**Guide tab:** add one line to the legend:

```html
<span id="guide-medkit" class="hidden">
  <i class="sw" style="background:#8ee59e;box-shadow:0 0 6px #8ee59e"></i>
  Syringe 💉: use a medic kit on a bitten (orange) building to save it before it turns.
</span>
```

`render()` removes the `hidden` class when `snap.medkits !== undefined && game.level.rules.medkits > 0`.

---

## Data Models

### `Night` dataclass (updated)

```python
@dataclass
class Night:
    graph: nx.Graph
    rng: random.Random
    rules: dict
    status: dict          # building_id -> "human" | "infected" | "zombie"
    barricades: dict = field(default_factory=dict)   # building_id -> strength (int)
    planks: int = 0
    medkits: int = 0      # NEW: consumable cure items
    hour: int = 0
    over: bool = False
    patient_zero: str = ""
    this_hour: dict = field(default_factory=dict)
```

### Snapshot JSON (updated)

All existing keys are unchanged. One key is added:

```json
{
  "status":    { "building_id": "human|infected|zombie", ... },
  "barricades":{ "building_id": 3, ... },
  "planks":    3,
  "medkits":   2,
  "hour":      0,
  "over":      false,
  "saved":     1250,
  "total":     1500,
  "level":     "the-cure",
  "dawn":      10,
  "goal":      45,
  "report":    { "turned": [], "bites": [], "attacks": [], "broken": [], "new_planks": 0 },
  "message":   null,
  "result":    null,
  "blocked":   [],
  "patient_zero": null,
  "stars":     null
}
```

### Level JSON entry

```json
{
  "id":        "the-cure",
  "name":      "5. The Cure",
  "map":       "The whole campus",
  "lesson":    "...",
  "buildings": "all",
  "patient_zero": null,
  "rules": {
    "p":          0.45,
    "strength":   3,
    "planks":     3,
    "plank_every":2,
    "medkits":    2,
    "hidden":     true,
    "dawn":       10
  },
  "goal":    45,
  "events":  true
}
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: `medkits` initialization round-trip

*For any* non-negative integer `k`, calling `new_night` with `rules={"medkits": k}` (plus any other valid fields) must produce a `Night` where `night.medkits == k`.

**Validates: Requirements 1.2**

---

### Property 2: Successful heal reverts status and costs one kit

*For any* `Night` where `night.medkits >= 1` and `night.status[node] == INFECTED`, calling `heal(night, node)` must return `"cured"`, set `night.status[node]` to `HUMAN`, and reduce `night.medkits` by exactly 1.

**Validates: Requirements 2.1**

---

### Property 3: Heal with zero kits is a no-op

*For any* `Night` where `night.medkits == 0` and *for any* node in that Night, calling `heal(night, node)` must return `"No medic kits left."` and leave `night.status` and `night.medkits` completely unchanged.

**Validates: Requirements 2.2**

---

### Property 4: `heal` never creates new zombies

*For any* `Night` object (any combination of statuses, medkits count, hour, and `over` flag) and *for any* node identifier belonging to that Night, calling `heal(night, node)` must not increase the number of buildings with status `ZOMBIE`.

**Validates: Requirements 2.6**

---

### Property 5: `heal_building` snapshot structure round-trip

*For any* node passed to `heal_building`, the returned JSON must contain both a `"result"` key (whose value matches what `game.heal` returned) and a `"medkits"` key (whose value equals `NIGHT.medkits` after the call).

**Validates: Requirements 4.2, 4.3**

---

## Error Handling

| Scenario | Layer | Handling |
|---|---|---|
| Player clicks a ZOMBIE building while armed | Python `heal()` | Returns `"Too late, the building has turned."` |
| Player clicks a HUMAN building while armed | Python `heal()` | Returns `"This building is not infected."` |
| `heal_building` called after `night.over` | Python `heal()` | Returns `"Dawn has come."` |
| `heal_building` called with zero kits | Python `heal()` | Returns `"No medic kits left."` |
| Any non-`"cured"` result from `heal_building` | JavaScript | Exits armed state; displays message in toast |
| Level JSON missing `"medkits"` key | Python `new_night` | `rules.get("medkits", 0)` → defaults to 0; levels 1–4 unaffected |

The only user-visible error channel is the existing toast. No new error UI is needed.

---

## Testing Strategy

### Unit tests (`tests/test_game.py`)

Five concrete example tests for `heal()`, each one sentence:

1. Healing an `INFECTED` building with kits available succeeds and decrements `medkits`.
2. Healing with `medkits == 0` returns the correct error and changes nothing.
3. Healing a `ZOMBIE` building returns the correct error and changes nothing.
4. Healing a `HUMAN` building returns the correct error and changes nothing.
5. Healing after `night.over == True` returns the correct error and changes nothing.

One example test for `new_night` without a `"medkits"` key to confirm the default of 0.

One example test for `heal_building` in `tests/test_web_api.py`: starts a night on the "the-cure" level, finds an infected building, calls `heal_building`, asserts the snapshot has `"result": "cured"` and `"medkits"` matches.

### Property tests (`tests/test_game.py`)

The project uses [Hypothesis](https://hypothesis.readthedocs.io/). Each property runs a minimum of 100 examples.

**Property 1 — medkits init round-trip**
Tag: `Feature: level-5-the-cure, Property 1: medkits initialization round-trip`
Generator: `st.integers(min_value=0, max_value=20)` for `k`.

**Property 2 — successful heal**
Tag: `Feature: level-5-the-cure, Property 2: Successful heal reverts status and costs one kit`
Generator: build a `Night` via `new_night(small_campus(), ...)`, manually set one node to `INFECTED` and `night.medkits` to a positive integer drawn from `st.integers(1, 10)`.

**Property 3 — no-kit guard**
Tag: `Feature: level-5-the-cure, Property 3: Heal with zero kits is a no-op`
Generator: build any `Night`, set `night.medkits = 0`, draw any node with `st.sampled_from`.

**Property 4 — heal never creates zombies**
Tag: `Feature: level-5-the-cure, Property 4: heal never creates new zombies`
Generator: build a `Night` via `new_night(small_campus(), seed=st.integers(...))`, draw a node from `st.sampled_from(sorted(night.status))`, draw `night.medkits` from `st.integers(0, 5)`, draw `night.over` from `st.booleans()`. Count zombies before and after `heal`.

**Property 5 — snapshot structure**
Tag: `Feature: level-5-the-cure, Property 5: heal_building snapshot structure round-trip`
This property calls `web_api.heal_building` after seeding a night in the test; it verifies that every returned snapshot JSON contains `"result"` and `"medkits"` and that `"medkits"` matches `NIGHT.medkits`.

### Configuration

```ini
# Already in pytest.ini — no change needed.
```

Hypothesis `@settings(max_examples=150)` is used for properties 2–4 (matching the convention already in `test_game.py`).
