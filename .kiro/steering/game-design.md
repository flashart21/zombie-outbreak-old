---
inclusion: always
---

# ZombieOutbreak – Game Design Rules

- **Difficulty**: easy to pick up, hard to win. Early levels are forgiving; later levels punish careless play.
- **Pacing**: turn-based. Nothing moves until the player clicks **Next Hour**.
- **Level structure**: levels are data in `data/levels.json`. Each level teaches at most one new mechanic.
- **Lesson line**: every level has a `"lesson"` field — one plain sentence that names the new rule, shown before play starts.
- **Logic lives in Python**: all game rules (spread, quarantine, mechanics) go in `zombie/`. Everything is unit-tested and property-tested with Hypothesis.
- **Web layer is display only**: `ui/` reads state from `zombie/web_api.py` and draws it. No game rules in the interface code.
- **Visual clarity**: every mechanic must have a distinct visual sign on the map (icon, color, or animation).
- **Guide tab**: every mechanic gets exactly one line in the in-game Guide tab.
- **Radio messages**: every mechanic triggers a flavour line delivered as a radio broadcast message.
- **Style**: dark palette, blood-red accents, Creepster font for titles, Halloween spooky tone throughout.
- **Audio**: Web Audio API only — synthesised sounds, no audio files.
