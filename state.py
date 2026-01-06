# state.py
from __future__ import annotations
import json
from dataclasses import dataclass
from typing import Any, Dict

@dataclass
class WorldState:
    data: Dict[str, Any]

    @staticmethod
    def load(path: str) -> "WorldState":
        with open(path, "r", encoding="utf-8") as f:
            return WorldState(json.load(f))

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def apply_director_move(self, move: Dict[str, Any]) -> None:
        # keep your existing logic (or no-op)
        self.data.setdefault("last_events", []).append({"type": "director_move", "move": move})

    def apply_choice(self, choice: Dict[str, Any], current_scene: str | None = None) -> None:
        """
        Minimal state update based on choice risk.
        """
        risk = float(choice.get("risk", 0.5))

        # resources.time decreases
        self.data.setdefault("resources", {}).setdefault("time", 5)
        self.data["resources"]["time"] = max(0, self.data["resources"]["time"] - 1)

        # threat increases with risk
        self.data.setdefault("threat", {}).setdefault("level", 0.3)
        self.data["threat"]["level"] = min(1.0, self.data["threat"]["level"] + 0.15 * risk)

        # store last event
        self.data.setdefault("last_events", []).append({
            "type": "choice",
            "id": choice.get("id"),
            "text": choice.get("text"),
            "risk": risk,
            "scene": current_scene
        })
