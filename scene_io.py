# scene_io.py
from __future__ import annotations
import json
from typing import Any, Dict, Optional

def parse_scene_json(text: str | Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Parse JSON text and validate schema; returns normalized dict or None.
    """
    if isinstance(text, dict):
        return _validate_and_normalize(text)
    if not isinstance(text, str):
        return None
    obj = _best_effort_loads(text)
    if obj is None:
        return None
    return _validate_and_normalize(obj)

def _best_effort_loads(text: str) -> Optional[Dict[str, Any]]:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None

def build_fallback_scene(state: Dict[str, Any], mode: str = "turn") -> Dict[str, Any]:
    """
    Deterministic fallback scene for invalid LLM output.
    mode: "intro" or "turn"
    """
    player = state.get("actors", {}).get("player", {})
    name = player.get("name", "The player")
    setting = state.get("world", {}).get("setting", {})
    genre = setting.get("genre", "story")
    tone = setting.get("tone", "tense")
    rules = setting.get("rules", [])
    rules_text = ", ".join(rules) if isinstance(rules, list) and rules else "no special rules"

    goals = state.get("goals_active", [])
    goal_text = "Stay focused on the objective."
    if isinstance(goals, list) and goals:
        g = goals[0]
        if isinstance(g, dict) and g.get("text"):
            goal_text = str(g.get("text"))

    threat_level = state.get("threat", {}).get("level", 0.2)
    base_risk = _clamp(float(threat_level) + 0.1, 0.1, 0.9)

    threads = state.get("threads_open", [])
    lead_text = "Investigate a nearby anomaly"
    if isinstance(threads, list) and threads:
        t = threads[0]
        if isinstance(t, dict) and t.get("text"):
            lead_text = f"Investigate: {t.get('text')}"

    if mode == "intro":
        scene = (
            f"{name} enters a {genre} scenario with a {tone} tone. "
            f"Rules apply: {rules_text}. "
            f"Current objective: {goal_text}. "
            "The situation is stable but uncertain, inviting a first move."
        )
    else:
        scene = (
            f"The situation continues under a {tone} atmosphere. "
            f"{name} weighs the next move toward the objective. "
            f"Threat remains present at a manageable level. "
            "Two viable paths present themselves."
        )

    return {
        "scene": scene,
        "choices": [
            {"id": "A", "text": f"Advance toward the goal: {goal_text}", "risk": _clamp(base_risk, 0.0, 1.0)},
            {"id": "B", "text": lead_text, "risk": _clamp(base_risk + 0.2, 0.0, 1.0)},
        ],
    }

def _validate_and_normalize(obj: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if not isinstance(obj, dict):
        return None
    scene = obj.get("scene")
    choices = obj.get("choices")
    if not isinstance(scene, str) or not scene.strip():
        return None
    if not isinstance(choices, list) or len(choices) != 2:
        return None

    normalized = []
    seen = set()
    for c in choices:
        if not isinstance(c, dict):
            return None
        cid = c.get("id")
        text = c.get("text")
        risk = c.get("risk")
        if cid not in {"A", "B"}:
            cid = "A" if "A" not in seen else "B"
        if not isinstance(text, str) or not text.strip():
            return None
        try:
            risk_f = float(risk)
        except Exception:
            risk_f = 0.5
        risk_f = _clamp(risk_f, 0.0, 1.0)
        seen.add(cid)
        normalized.append({"id": cid, "text": text.strip(), "risk": risk_f})

    by_id = {c["id"]: c for c in normalized}
    if "A" not in by_id or "B" not in by_id:
        return None

    return {"scene": scene.strip(), "choices": [by_id["A"], by_id["B"]]}

def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))
