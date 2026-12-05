import asyncio
import json

from langchain_core.runnables import RunnableLambda

from app.chat.routing import ModelRouteDecision
from finetune.eval_router import evaluate, score
from finetune.router_dataset import load_labels, split, to_example


def test_labels_are_valid_and_cover_every_route() -> None:
    rows = load_labels()
    assert len(rows) >= 60
    assert {row["route"] for row in rows} == {"direct", "quick_rag", "deep_rag"}


def test_split_is_deterministic_stratified_and_disjoint() -> None:
    rows = load_labels()
    train, validation = split(rows)
    assert split(rows) == (train, validation)
    assert {r["question"] for r in train}.isdisjoint({r["question"] for r in validation})
    assert len(train) + len(validation) == len(rows)
    assert {r["route"] for r in validation} == {"direct", "quick_rag", "deep_rag"}


def test_examples_use_the_production_prompt_and_a_valid_decision() -> None:
    example = to_example({"question": "What were Apple's net sales?", "route": "quick_rag"})
    roles = [message["role"] for message in example["messages"]]
    assert roles == ["system", "user", "assistant"]
    assert example["messages"][0]["content"].startswith("You route requests")
    decision = ModelRouteDecision.model_validate_json(example["messages"][2]["content"])
    assert decision.route == "quick_rag" and decision.answer is None


def test_score_counts_unsafe_direct_routing() -> None:
    result = score(["direct", "quick_rag", None], ["quick_rag", "quick_rag", "deep_rag"])
    assert result["accuracy"] == round(1 / 3, 3)
    assert result["unsafe_direct"] == 1


def test_evaluate_records_errors_without_stopping() -> None:
    rows = [{"question": "a", "route": "quick_rag"}, {"question": "boom", "route": "deep_rag"}]

    def route(messages):
        if messages[1].content == "boom":
            raise TimeoutError
        return ModelRouteDecision(route="quick_rag")

    result = asyncio.run(evaluate(RunnableLambda(route), rows))
    assert result["accuracy"] == 0.5 and result["errors"] == 1


def test_a_router_model_takes_the_route_role_with_fast_as_backup() -> None:
    from langchain_core.runnables.fallbacks import RunnableWithFallbacks

    from app.assistant.models import build_chat_models
    from app.config import Settings

    models = build_chat_models(
        Settings(_env_file=None, OPENAI_ROUTER_MODEL="openai:ft:gpt-4.1-nano:org:dc-router:abc")
    )
    assert isinstance(models.route, RunnableWithFallbacks)
    assert models.route.runnable.breaker.name == "openai:ft:gpt-4.1-nano:org:dc-router:abc"
    assert json.dumps(load_labels())  # dataset stays serialisable for upload
