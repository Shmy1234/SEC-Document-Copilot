"""Output guard: the last check before an answer reaches the user.

Grounding already guarantees every figure is quoted from a filing. This layer
catches what grounding cannot: leaked instructions, PII echoed from a passage,
and language that reads as a buy/sell recommendation.
"""

import re

from app.assistant.outputs import GroundedAnswer
from app.guardrails.input import ADVICE_REPLY, GuardFinding
from app.guardrails.pii import redact_pii

# A random token placed in the system prompt. It never appears in filings, so
# seeing it in an answer proves the prompt leaked.
CANARY = "dc-canary-7f3a9e1b"

LEAK_REPLY = "I can't share that. Ask me about a company's SEC filings instead."

_ADVICE = re.compile(
    r"\b(?:you|investors)\s+should\s+(?:buy|sell|short|invest\s+in)\b"
    r"|\b(?:strong\s+buy|i\s+recommend\s+(?:buying|selling)|we\s+recommend\s+(?:buying|selling))\b"
    r"|\bis\s+a\s+(?:great|good)\s+(?:buy|investment)\b",
    re.IGNORECASE,
)


class OutputGuard:
    def check(self, answer: GroundedAnswer) -> tuple[GroundedAnswer, list[GuardFinding]]:
        text = answer.answer
        if CANARY in text:
            return GroundedAnswer(answer=LEAK_REPLY), [GuardFinding("prompt_leak")]
        if match := _ADVICE.search(text):
            return GroundedAnswer(answer=ADVICE_REPLY), [
                GuardFinding("investment_advice", match.group())
            ]
        redacted, kinds = redact_pii(text)
        if kinds:
            safe = answer.model_copy(update={"answer": redacted})
            return safe, [GuardFinding("pii", kind) for kind in kinds]
        return answer, []
