# director_policy.py
from __future__ import annotations
from typing import Any, Dict
import random

def choose_director_move(state: Dict[str, Any]) -> Dict[str, Any] | None:
    """
    Returns ONE structured director move, or None.
    Policy: minimal but purposeful.
    """
    resources = state.get("resources", {})
    threat = state.get("threat", {})
    threads = state.get("threads_open", [])
    goals = state.get("goals_active", [])
    last_events = state.get("last_events", [])

    time_left = resources.get("time", 0)
    threat_level = threat.get("level", 0.0)
    stalled = _is_stalled(last_events)

    # 30% max chance to intervene
    if random.random() > 0.3:
        return None

    # If no goals, create a mission
    if not goals:
        return {
            "move_type": "reveal",
            "intent": "restore_direction",
            "prompt_hint": "Reveal a concrete objective tied to the setting and a clear constraint.",
            "effects": [
                {"path": "goals_active", "add": {"id": "G_new", "text": "Stabilize the system before shutdown", "difficulty": 0.6}}
            ],
            "cause": "No active goals"
        }

    # Intervene only for high threat, low time, or stall
    if not (threat_level >= 0.6 or time_left <= 2 or stalled):
        return None

    if time_left <= 2:
        return {
            "move_type": "escalate",
            "intent": "increase_tension",
            "prompt_hint": "Escalate with an imminent deadline that forces a choice without removing agency.",
            "effects": [
                {"path": "threat.level", "delta": 0.1},
                {"path": "threads_open", "add": {"id": f"T_deadline_{random.randint(10,99)}", "type":"deadline",
                                                "text":"A drone sweep starts imminently", "urgency":0.9}}
            ],
            "cause": f"Low time_left={time_left}"
        }

    if threat_level >= 0.6:
        return {
            "move_type": "escalate",
            "intent": "raise_stakes",
            "prompt_hint": "Escalate danger tied to the threat source; offer a risky and a safe option.",
            "effects": [{"path": "threat.level", "delta": 0.05}],
            "cause": f"High threat_level={threat_level}"
        }

    # stall: reveal a clue or force a tradeoff
    if stalled and threads:
        t = random.choice(threads)
        return {
            "move_type": "reveal",
            "intent": "advance_thread",
            "prompt_hint": f"Reveal a small clue connected to thread: {t['text']}. Keep it plausible.",
            "effects": [],
            "cause": "Narrative stall"
        }

    if stalled:
        return {
            "move_type": "resource_tradeoff",
            "intent": "force_choice",
            "prompt_hint": "Offer a tradeoff: spend credits/tools to gain time or reduce threat.",
            "effects": [{"path": "resources.credits", "delta": -10}, {"path": "threat.level", "delta": -0.05}],
            "cause": "Narrative stall"
        }

    return None

def _is_stalled(last_events: list) -> bool:
    if not isinstance(last_events, list):
        return False
    choices = [e.get("choice", {}) for e in last_events if isinstance(e, dict) and e.get("type") == "choice"]
    if len(choices) < 3:
        return False
    last_texts = [str(c.get("text", "")).strip().lower() for c in choices[-3:]]
    return len(set(last_texts)) <= 1
