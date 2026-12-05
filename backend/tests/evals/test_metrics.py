import pytest

from evals.metrics import (
    classification,
    hit_at_k,
    ndcg_at_k,
    percentile,
    precision_at_k,
    reciprocal_rank,
)

RANKING = [False, True, False, True]


def test_hit_and_precision_at_k() -> None:
    assert hit_at_k(RANKING, 1) == 0.0
    assert hit_at_k(RANKING, 2) == 1.0
    assert precision_at_k(RANKING, 4) == 0.5


def test_reciprocal_rank_uses_first_hit() -> None:
    assert reciprocal_rank(RANKING) == 0.5
    assert reciprocal_rank([False, False]) == 0.0


def test_ndcg_is_one_for_ideal_order_and_lower_otherwise() -> None:
    assert ndcg_at_k([True, True, False], 3) == 1.0
    assert 0 < ndcg_at_k(RANKING, 4) < 1
    assert ndcg_at_k([False, False], 2) == 0.0


def test_percentile_nearest_rank() -> None:
    assert percentile([10, 20, 30, 40], 50) == 20
    assert percentile([10, 20, 30, 40], 95) == 40
    assert percentile([], 50) == 0.0


def test_classification_counts_false_positives() -> None:
    result = classification([True, True, False], [True, False, True])
    assert result["precision"] == pytest.approx(0.5)
    assert result["recall"] == pytest.approx(0.5)
    assert result["false_positives"] == 1


def test_retrieval_relevance_needs_company_and_every_keyword_group() -> None:
    import importlib

    module = importlib.import_module("evals.retrieval_eval")
    case = {"tickers": ["AMZN"], "keywords": [["aws"], ["operating income"]]}
    assert module.is_relevant("AWS operating income rose", "AMZN", case)
    assert not module.is_relevant("AWS operating income rose", "MSFT", case)
    assert not module.is_relevant("AWS sales rose", "AMZN", case)
    assert len(module.GOLDEN) >= 20
