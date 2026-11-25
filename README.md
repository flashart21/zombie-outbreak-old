# ZombieOutbreak

A zombie outbreak starts on a university campus. Choose which buildings to quarantine and save as many students as possible.

Built for the [Kiroween 2026](https://kiroween.devpost.com/) hackathon (Costume Contest category) with [Kiro](https://kiro.dev).

## How it works

The campus is a graph: buildings are nodes, paths are edges. Each turn, every zombie building infects each healthy neighbour with probability `p`. Quarantined buildings block the spread. The app recommends the most strategic buildings to close (betweenness centrality) and compares quarantine strategies over 100 Monte Carlo runs.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
pytest
```

## How we used Kiro

_To be written: spec-driven development (`.kiro/specs/`), steering rules (`.kiro/steering/`), hooks, and what we learned._

## License

MIT
