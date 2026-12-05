"""Supervised fine-tuning data for the router (OpenAI chat format).

The router is a three-way classifier that runs on every turn, so it is the
best candidate in the system for distillation: a small fine-tuned model that
matches the prompted model's decisions cuts latency and cost on every request.
Examples use the production routing prompt so the fine-tuned model sees at
inference exactly what it saw in training.
"""

import hashlib
import json
from pathlib import Path

from app.chat.routing import ModelRouteDecision, routing_messages

LABELS = Path(__file__).with_name("data") / "router_labels.json"
VALIDATION_SHARE = 0.25


def load_labels(path: Path = LABELS) -> list[dict]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    for row in rows:
        ModelRouteDecision(route=row["route"], answer=row.get("answer"))  # validate labels
    return rows


def _hash(row: dict) -> bytes:
    return hashlib.sha256(row["question"].encode()).digest()


def split(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Deterministic, stratified split: within each route, questions are ordered
    by hash and the first quarter is held out. Stable across runs and machines,
    and every route is represented in validation."""
    train, validation = [], []
    for route in sorted({row["route"] for row in rows}):
        group = sorted((row for row in rows if row["route"] == route), key=_hash)
        cut = max(1, round(len(group) * VALIDATION_SHARE))
        validation += group[:cut]
        train += group[cut:]
    return train, validation


def to_example(row: dict) -> dict:
    messages = [
        {"role": "system" if message.type == "system" else "user", "content": message.content}
        for message in routing_messages(row["question"])
    ]
    decision = ModelRouteDecision(route=row["route"], answer=row.get("answer"))
    messages.append({"role": "assistant", "content": decision.model_dump_json(exclude_none=False)})
    return {"messages": messages}


def write_jsonl(rows: list[dict], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(to_example(row)) + "\n" for row in rows), encoding="utf-8")
    return path
