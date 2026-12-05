from evals import offline


def test_offline_suites_meet_their_gates() -> None:
    report = offline.run()
    assert report["failures"] == []
    assert set(report["suites"]) == {"guardrails", "query_analysis", "cache_safety"}


def test_a_metric_below_its_gate_is_reported(monkeypatch) -> None:
    monkeypatch.setitem(offline.SUITES, "guardrails", lambda: ({"recall": 0.5}, []))
    assert offline.run()["failures"] == ["guardrails.recall=0.500 < 0.95"]


def test_markdown_lists_every_metric() -> None:
    table = offline.to_markdown(offline.run())
    assert "| guardrails | recall |" in table and "| cache_safety | accuracy |" in table
