"""Offline-safe routing contracts for KidTerm's six mascot companions.

This module plans work; it does not execute terminal commands or claim that tools
have run. Host applications must enforce permissions and verify tool results.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Mapping
import json
from pathlib import Path

_MODULE_DIR = Path(__file__).resolve().parent
PROFILE_PATH = (
    _MODULE_DIR / "characters.json"
    if (_MODULE_DIR / "characters.json").is_file()
    else _MODULE_DIR.parent / "profiles" / "characters.json"
)


@dataclass(frozen=True)
class Mascot:
    id: str
    name: str
    title: str
    role: str
    domains: tuple[str, ...]
    skills: tuple[str, ...]
    greeting: str


@dataclass(frozen=True)
class ActionPlan:
    character: str
    intent: str
    explanation: str
    suggested_tools: tuple[str, ...] = ()
    permission_required: bool = False
    execution_status: str = "not_started"

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["suggested_tools"] = list(self.suggested_tools)
        return value


class MascotEngine:
    """Registry and intent router; safe by default and independent of an LLM."""

    def __init__(self, profile_path: Path | str = PROFILE_PATH):
        raw = json.loads(Path(profile_path).read_text(encoding="utf-8"))
        self._characters = {
            item["id"]: Mascot(
                id=item["id"], name=item["name"], title=item["title"],
                role=item["role"], domains=tuple(item["domains"]),
                skills=tuple(item["skills"]), greeting=item["greeting"],
            )
            for item in raw["characters"]
        }
        if len(self._characters) != 6:
            raise ValueError("KidTerm Mascot Universe must register exactly six characters.")

    @property
    def characters(self) -> tuple[Mascot, ...]:
        return tuple(self._characters.values())

    def get_character(self, character_id: str) -> Mascot:
        try:
            return self._characters[character_id]
        except KeyError as exc:
            raise ValueError(f"Unknown mascot: {character_id}") from exc

    def route(self, request: str, preferred_character: str | None = None) -> ActionPlan:
        """Return a proposed plan. No shell, network, or device action is performed."""
        text = request.casefold()
        if preferred_character:
            mascot = self.get_character(preferred_character)
        elif any(word in text for word in ("math", "equation", "quaternion", "calculate")):
            mascot = self.get_character("MathWise")
        elif any(word in text for word in ("geometry", "3d", "shape", "coordinate")):
            mascot = self.get_character("GeoFox")
        elif any(word in text for word in ("pattern", "algorithm", "debug", "bug")):
            mascot = self.get_character("PatternPanda")
        elif any(word in text for word in ("challenge", "practice", "quiz", "solve")):
            mascot = self.get_character("DragonMath")
        elif any(word in text for word in ("invent", "science", "experiment", "research")):
            mascot = self.get_character("SpaceCat")
        else:
            mascot = self.get_character("KT")

        intent, tools, permission, explanation = self._plan_for(mascot.id, text)
        return ActionPlan(
            character=mascot.id, intent=intent, explanation=explanation,
            suggested_tools=tools, permission_required=permission,
        )

    @staticmethod
    def _plan_for(character_id: str, text: str) -> tuple[str, tuple[str, ...], bool, str]:
        if character_id == "KT":
            if any(word in text for word in ("build", "compile", "package", "release")):
                return ("build_assistance", ("kidterm.build_status", "kidterm.build_dispatch"),
                        True, "K-T can prepare a build plan; dispatch requires user approval.")
            if "terminal" in text or "command" in text:
                return ("terminal_guidance", ("kidterm.terminal.explain",), False,
                        "K-T can explain commands and output; execution remains separately permissioned.")
            return ("kidterm_help", ("kidterm.help",), False, "K-T is the general KidTerm guide.")
        if character_id == "MathWise":
            return ("math_explanation", ("mathmind.compute",), False,
                    "MathWise can explain the mathematics and optionally request MathMind computation.")
        if character_id == "GeoFox":
            return ("geometry_exploration", ("mathmind.geometry", "trigear.geometry"), False,
                    "GeoFox can plan a geometry or spatial-design task.")
        if character_id == "PatternPanda":
            return ("logic_analysis", ("kidterm.code_review",), False,
                    "PatternPanda can analyze logic; edits and execution require separate approval.")
        if character_id == "DragonMath":
            return ("guided_practice", ("kidterm.learning.challenge",), False,
                    "DragonMath can generate a guided practice activity.")
        return ("invention_research", ("kidterm.research.plan",), False,
                "SpaceCat can organize an invention or experiment plan; external research needs approval.")


def verified_execution_message(result: Mapping[str, Any]) -> str:
    """Build status language only from an explicit host execution result."""
    status = result.get("status")
    if status == "success" and result.get("verified") is True:
        return "The requested action completed and the host verified its result."
    if status == "error":
        return "The requested action did not complete: " + str(result.get("message", "unknown error"))
    return "The action has not been verified as complete."
