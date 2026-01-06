# Narrative Director (CLI)

This project explores how narrative structure and state constraints can improve reliability and player agency in LLM-driven interactive systems.

An interactive story engine that uses a local LLM to produce structured JSON scenes with two choices, updates a persistent world state, and logs each turn for analysis.

## What It Does
- Starts from a JSON world state and generates an intro scene anchored to the setting and goals.
- Runs a turn-based loop where each turn includes a scene and exactly two choices (A/B).
- Applies choice consequences to state (threat, resources, goals, threads) and records narrative memory.
- Logs every turn to JSONL for debugging and portfolio analysis.

## How It Works (High Level)
1. Load `data/initial_state.json`.
2. Generate Scene 0 (intro) from the current state.
3. Print scene + choices, collect A/B input.
4. Apply the choice to state and save.
5. Repeat with the next scene.

## Reliability & Guarantees
We guarantee: (1) every scene presents exactly two choices (A/B), (2) the loop never skips a turn, and (3) if the model returns invalid JSON, the system retries once and then falls back to a deterministic, state-consistent scene so the game continues. We do not guarantee realism, long-term narrative coherence, or model truthfulness; the model can still hallucinate or drift. This isolates system-level guarantees (structure, continuity, fallback) from model-level uncertainty, allowing meaningful experimentation without relying on model quality alone.

## Project Files
- `app.py`: main loop, input handling, logging.
- `llm_ollama.py`: LLM calls and retry prompts.
- `scene_io.py`: JSON parsing/validation and fallback generation.
- `state.py`: world state and consequence logic.
- `director_policy.py`: director moves policy.
- `configs.py`: model and path settings.
- `logger.py`: JSONL logging.

## Run
```bash
/Volumes/Senza nome/narrative-director/.venv/bin/python app.py
```

## Research Direction
This prototype serves as a testbed for studying:
- How constrained choice structures affect perceived agency.
- Tradeoffs between narrative control and player freedom.
- Reliability techniques (validation, fallback) for LLM-driven interactive systems.

## Logs & Metrics
Use `logs/chat.jsonl` to analyze reliability and trajectory metrics such as threat over turns, risk distributions, and choice patterns.
