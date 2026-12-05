"""Human-in-the-loop approval for expensive deep research.

Deep research on a broad question can plan several searches and many model
calls. With approval on, the turn graph pauses after planning (a LangGraph
`interrupt`), the client shows the plan, and an analyst approves it, trims or
rewrites the sub-queries, or declines and takes a quick one-pass answer instead.
The paused state lives in a checkpointer keyed by chat thread and approval id,
so the decision can arrive in a later HTTP request.
"""

from dataclasses import dataclass

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from pydantic import AliasChoices, BaseModel, Field

from app.assistant.planner import SubQuery

# State types a paused turn holds; registered so the checkpointer restores them
# as models without falling back to unsafe deserialisation.
_CHECKPOINT_TYPES = [
    ("app.assistant.planner", "SubQuery"),
    ("app.assistant.outputs", "GroundedAnswer"),
    ("app.assistant.outputs", "Citation"),
    ("app.retrieval.schemas", "SourcePassage"),
    ("app.retrieval.schemas", "FusedChunk"),
    ("app.retrieval.schemas", "ChunkReference"),
    ("app.retrieval.schemas", "RetrievalFilters"),
]

MAX_EDITED_SUB_QUERIES = 4


@dataclass(frozen=True)
class ApprovalPolicy:
    """Ask before deep research that plans at least `min_sub_queries` searches."""

    min_sub_queries: int = 3

    def requires(self, plan: list[SubQuery]) -> bool:
        return len(plan) >= self.min_sub_queries


class ApprovalDecision(BaseModel):
    approved: bool
    sub_queries: list[str] | None = Field(
        default=None,
        validation_alias=AliasChoices("sub_queries", "subQueries"),
        max_length=MAX_EDITED_SUB_QUERIES,
        description="Optional edited plan: the queries to run instead of the proposed ones.",
    )


def approval_request(question: str, plan: list[SubQuery]) -> dict[str, object]:
    return {
        "kind": "research_plan",
        "question": question,
        "sub_queries": [sub_query.model_dump() for sub_query in plan],
        # The verbatim question was already searched during routing.
        "estimated_searches": len(plan),
    }


def build_checkpointer() -> InMemorySaver:
    """Process-local checkpoints; a multi-replica deploy would use PostgresSaver."""
    return InMemorySaver(serde=JsonPlusSerializer(allowed_msgpack_modules=_CHECKPOINT_TYPES))
