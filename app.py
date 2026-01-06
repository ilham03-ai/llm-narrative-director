# app.py
from __future__ import annotations
from state import WorldState
from director_policy import choose_director_move
from llm_ollama import (
    generate_intro_scene,
    generate_intro_scene_retry,
    generate_scene,
    generate_scene_retry,
)
from logger import log_event
from configs import LOG_PATH, STATE_PATH
from scene_io import build_fallback_scene, parse_scene_json

def _ask_ab() -> str:
    while True:
        s = input("\nChoose [A/B]: ").strip().upper()
        if s in {"A", "B"}:
            return s
        print("Please type only A or B.")

def _parse_scene_json(scene_text: str) -> dict | None:
    return parse_scene_json(scene_text)

def _state_snapshot(data: dict) -> dict:
    threat_level = data.get("threat", {}).get("level")
    resources = data.get("resources", {})
    threads = data.get("threads_open", [])
    goals = data.get("goals_active", [])
    return {
        "threat_level": threat_level,
        "time": resources.get("time"),
        "threads_open": [{"id": t.get("id"), "urgency": t.get("urgency")} for t in threads if isinstance(t, dict)],
        "goals_active": [{"id": g.get("id"), "difficulty": g.get("difficulty")} for g in goals if isinstance(g, dict)],
    }

def main():
    ws = WorldState.load(STATE_PATH)
    history = []

    print("Narrative Director (MVP). Type 'exit' to stop.\n")
    print("Set your name (optional). Press Enter to skip.")
    name = input("You: ").strip()
    if name:
        ws.data.setdefault("actors", {}).setdefault("player", {}).setdefault("name", name)
        ws.save(STATE_PATH)

    # Scene 0: intro anchored to initial state
    intro_source = "model"
    intro_text = generate_intro_scene(ws.data)
    intro_obj = _parse_scene_json(intro_text)
    if intro_obj is None:
        intro_source = "retry"
        intro_text = generate_intro_scene_retry(ws.data)
        intro_obj = _parse_scene_json(intro_text)
    if intro_obj is None:
        intro_source = "fallback"
        intro_obj = build_fallback_scene(ws.data, mode="intro")

    ws.data.setdefault("narrative", {})["current_scene"] = intro_obj["scene"]
    print("\nDirector:\n" + intro_obj["scene"].strip() + "\n")
    a = intro_obj["choices"][0]
    b = intro_obj["choices"][1]
    print(f"A) {a['text']}")
    print(f"B) {b['text']}")

    choice_id = _ask_ab()
    chosen = a if choice_id == "A" else b

    ws.apply_choice(chosen, current_scene=intro_obj["scene"])
    ws.save(STATE_PATH)

    history.append({"role": "assistant", "content": intro_obj["scene"]})
    history.append({"role": "user", "content": f"CHOICE {chosen['id']}: {chosen['text']}"})

    log_event(LOG_PATH, {
        "type": "intro",
        "choice_id": chosen.get("id"),
        "choice_text": chosen.get("text"),
        "choice_risk": chosen.get("risk"),
        "director_move": None,
        "scene_source": intro_source,
        "scene": intro_obj["scene"],
        "choices": intro_obj["choices"],
        "state_snapshot": _state_snapshot(ws.data)
    })

    current_choice = chosen
    move = None

    while True:
        # director move (optional)
        move = choose_director_move(ws.data)
        if move:
            ws.apply_director_move(move)

        # generate scene JSON
        scene_source = "model"
        scene_text = generate_scene(ws.data, history, current_choice, move)
        scene_obj = _parse_scene_json(scene_text)
        if scene_obj is None:
            scene_source = "retry"
            scene_text = generate_scene_retry(ws.data, history, current_choice, move)
            scene_obj = _parse_scene_json(scene_text)
        if scene_obj is None:
            scene_source = "fallback"
            scene_obj = build_fallback_scene(ws.data, mode="turn")

        # persist current scene for state introspection
        ws.data.setdefault("narrative", {})["current_scene"] = scene_obj["scene"]

        # print scene + choices
        print("\nDirector:\n" + scene_obj["scene"].strip() + "\n")
        a = scene_obj["choices"][0]
        b = scene_obj["choices"][1]
        print(f"A) {a['text']}")
        print(f"B) {b['text']}")

        # ask for choice
        choice_id = _ask_ab()
        chosen = a if choice_id == "A" else b

        # apply consequences to world state
        ws.apply_choice(chosen, current_scene=scene_obj["scene"])
        ws.save(STATE_PATH)

        # update history for model
        history.append({"role": "assistant", "content": scene_obj["scene"]})
        history.append({"role": "user", "content": f"CHOICE {chosen['id']}: {chosen['text']}"})

        # logging
        log_event(LOG_PATH, {
            "type": "turn",
            "choice_id": chosen.get("id"),
            "choice_text": chosen.get("text"),
            "choice_risk": chosen.get("risk"),
            "director_move": move,
            "scene_source": scene_source,
            "scene": scene_obj["scene"],
            "choices": scene_obj["choices"],
            "state_snapshot": _state_snapshot(ws.data)
        })

        # next loop: the player's next input is the last chosen option
        current_choice = chosen

if __name__ == "__main__":
    main()
