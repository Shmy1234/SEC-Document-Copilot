"""PII detection and redaction shared by the input and output guards."""

import re

_PATTERNS: dict[str, re.Pattern[str]] = {
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "PHONE": re.compile(r"(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)"),
    "CARD": re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"),
}


def _luhn_valid(candidate: str) -> bool:
    digits = [int(ch) for ch in candidate if ch.isdigit()]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for index, digit in enumerate(reversed(digits)):
        if index % 2 == 1:
            digit = digit * 2 - 9 if digit * 2 > 9 else digit * 2
        total += digit
    return total % 10 == 0


def redact_pii(text: str) -> tuple[str, list[str]]:
    """Replace PII with typed placeholders; return the new text and the kinds found.

    Card numbers must pass the Luhn check so financial figures such as
    "391,035,000,000" are never mistaken for a card.
    """
    found: list[str] = []
    for kind, pattern in _PATTERNS.items():

        def replace(match: re.Match[str], kind: str = kind) -> str:
            if kind == "CARD" and not _luhn_valid(match.group()):
                return match.group()
            found.append(kind)
            return f"[REDACTED_{kind}]"

        text = pattern.sub(replace, text)
    return text, sorted(set(found))
