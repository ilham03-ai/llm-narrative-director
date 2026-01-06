# llm_ollama.py
from __future__ import annotations
import json
import requests
from typing import Any, Dict, List
from configs import MODEL_NAME, OLLAMA_URL, MAX_HISTORY_TURNS

def _system_prompt() -> str:
    return (
        "You are a Narrative Director for an interactive story.\n"
        "Preserve player agency and stay consistent with the provided world state.\n"
        "Each turn: write a short scene (3-6 sentences) reacting to the player's chosen option.\n"
        "If a Director Move is provided, incorporate it as the ONE narrative intervention.\n\n"
        "CRITICAL OUTPUT FORMAT:\n"
        "Return ONLY valid JSON. No markdown. No extra text.\n"
        "Schema:\n"
        "{\n"
        '  "scene": "string",\n'
        '  "choices": [\n'
        '    {"id":"A","text":"string","risk":0.0},\n'
        '    {"id":"B","text":"string","risk":0.0}\n'
        "  ]\n"
        "}\n"
        "Rules:\n"
        "- choices must be exactly 2: A and B\n"
        "- risk is a float between 0.0 and 1.0\n"
        "- keep choice texts concise and actionable\n"
    )

def _post_chat(messages: List[Dict[str, str]]) -> str:
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.7, "top_p": 0.9}
    }

    r = requests.post(OLLAMA_URL, json=payload, timeout=300)
    r.raise_for_status()
    data = r.json()
    return data["message"]["content"]

def _intro_messages(state: Dict[str, Any], retry: bool) -> List[Dict[str, str]]:
    messages = [{"role": "system", "content": _system_prompt()}]
    payload_context = {"world_state": state}
    retry_note = ""
    if retry:
        retry_note = (
            "Your previous response was invalid JSON or failed schema validation. "
            "Return ONLY valid JSON matching the schema.\n\n"
        )
    user_msg = (
        f"{retry_note}"
        "Intro Scene 0. No previous player choice.\n"
        "Context (JSON):\n"
        f"{json.dumps(payload_context, ensure_ascii=False)}\n\n"
        "Now produce the opening turn strictly following the JSON schema."
    )
    messages.append({"role": "user", "content": user_msg})
    return messages

def _turn_messages(
    state: Dict[str, Any],
    history: List[Dict[str, str]],
    player_choice: Dict[str, Any],
    director_move: Dict[str, Any] | None,
    retry: bool
) -> List[Dict[str, str]]:
    messages = [{"role": "system", "content": _system_prompt()}]
    messages += history[-MAX_HISTORY_TURNS:]

    payload_context = {
        "world_state": state,
        "player_choice": player_choice,   # {"id":"A","text":"...", "risk":0.3}
        "director_move": director_move
    }

    retry_note = ""
    if retry:
        retry_note = (
            "Your previous response was invalid JSON or failed schema validation. "
            "Return ONLY valid JSON matching the schema.\n\n"
        )
    user_msg = (
        f"{retry_note}"
        "Context (JSON):\n"
        f"{json.dumps(payload_context, ensure_ascii=False)}\n\n"
        "Now produce the next turn strictly following the JSON schema."
    )
    messages.append({"role": "user", "content": user_msg})
    return messages

def generate_intro_scene(state: Dict[str, Any]) -> str:
    messages = _intro_messages(state, retry=False)
    return _post_chat(messages)

def generate_intro_scene_retry(state: Dict[str, Any]) -> str:
    messages = _intro_messages(state, retry=True)
    return _post_chat(messages)

def generate_scene(
    state: Dict[str, Any],
    history: List[Dict[str, str]],
    player_choice: Dict[str, Any],
    director_move: Dict[str, Any] | None
) -> str:
    messages = _turn_messages(state, history, player_choice, director_move, retry=False)
    return _post_chat(messages)

def generate_scene_retry(
    state: Dict[str, Any],
    history: List[Dict[str, str]],
    player_choice: Dict[str, Any],
    director_move: Dict[str, Any] | None
) -> str:
    messages = _turn_messages(state, history, player_choice, director_move, retry=True)
    return _post_chat(messages)
