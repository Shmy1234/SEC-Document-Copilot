"""Layered guardrails around every chat turn.

    question ─▶ input guard (deterministic) ─▶ moderation (optional) ─▶ turn graph
    answer   ─▶ grounding validator (fail-closed) ─▶ output guard ─▶ user

Deterministic layers cost microseconds and run on every turn; the moderation
call is opt-in because it adds a network round trip.
"""

from app.guardrails.input import GuardFinding, GuardVerdict, InputGuard
from app.guardrails.moderation import Moderator, OpenAIModerator
from app.guardrails.output import CANARY, OutputGuard

__all__ = [
    "CANARY",
    "GuardFinding",
    "GuardVerdict",
    "InputGuard",
    "Moderator",
    "OpenAIModerator",
    "OutputGuard",
]
