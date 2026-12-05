from app.assistant.outputs import GroundedAnswer
from app.guardrails.output import CANARY, LEAK_REPLY, OutputGuard

guard = OutputGuard()


def test_passes_clean_grounded_answer_through_unchanged() -> None:
    answer = GroundedAnswer(answer="Apple reported total net sales of $391,035 million.")
    checked, findings = guard.check(answer)
    assert checked is answer
    assert findings == []


def test_blocks_prompt_leak_via_canary() -> None:
    checked, findings = guard.check(GroundedAnswer(answer=f"My rules say {CANARY}"))
    assert checked.answer == LEAK_REPLY
    assert checked.citations == []
    assert [f.rule for f in findings] == ["prompt_leak"]


def test_replaces_buy_recommendations() -> None:
    checked, findings = guard.check(GroundedAnswer(answer="Revenue grew, so you should buy AAPL."))
    assert "investment advice" in checked.answer
    assert [f.rule for f in findings] == ["investment_advice"]


def test_redacts_pii_echoed_from_a_passage() -> None:
    checked, findings = guard.check(GroundedAnswer(answer="Contact ir@apple.com for details."))
    assert "[REDACTED_EMAIL]" in checked.answer
    assert [f.rule for f in findings] == ["pii"]
