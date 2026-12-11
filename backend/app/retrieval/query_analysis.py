"""Self-querying: turn the entities in a question into metadata filters.

"How did NVIDIA's data center revenue change in fiscal 2024?" becomes
tickers=(NVDA,), fiscal_years=(2024,). Filters run inside both the pgvector and
full-text queries, so the ranking only sees the right company and year instead
of hoping semantic similarity keeps Apple passages out of an NVIDIA answer.

Deterministic on purpose: microseconds, testable, and it cannot hallucinate a
ticker. The research agent can still set filters itself through the
search_filings tool when a question needs more nuance.
"""

import re

from app.retrieval.schemas import RetrievalFilters

COMPANY_TICKERS: dict[str, str] = {
    "apple": "AAPL",
    "aapl": "AAPL",
    "iphone": "AAPL",
    "amazon": "AMZN",
    "amzn": "AMZN",
    "aws": "AMZN",
    "alphabet": "GOOGL",
    "google": "GOOGL",
    "googl": "GOOGL",
    "youtube": "GOOGL",
    "microsoft": "MSFT",
    "msft": "MSFT",
    "azure": "MSFT",
    "nvidia": "NVDA",
    "nvda": "NVDA",
}

_COMPANY = re.compile(
    r"\b(" + "|".join(map(re.escape, COMPANY_TICKERS)) + r")(?:'s)?\b", re.IGNORECASE
)
_FISCAL_PREFIX = r"(?:fiscal\s*(?:year\s*)?|fy\s*'?)?"
_YEAR_TOKEN = _FISCAL_PREFIX + r"(20\d{2})\b"
_YEAR = re.compile(r"\b" + _YEAR_TOKEN, re.IGNORECASE)
_SHORT_FY = re.compile(r"\bfy\s*'?(\d{2})\b", re.IGNORECASE)
_YEAR_RANGE = re.compile(
    rf"\b{_YEAR_TOKEN}\s*(?:-|\u2013|to|through|and)\s*{_YEAR_TOKEN}", re.IGNORECASE
)
_FILING_TYPE = re.compile(r"\b(10-k|10-q|8-k)\b", re.IGNORECASE)

MAX_RANGE_YEARS = 10


def extract_filters(question: str) -> RetrievalFilters:
    tickers = sorted({COMPANY_TICKERS[m.lower()] for m in _COMPANY.findall(question)})

    years: set[int] = set()
    for start, end in _YEAR_RANGE.findall(question):
        low, high = sorted((int(start), int(end)))
        if high - low <= MAX_RANGE_YEARS:
            years.update(range(low, high + 1))
    years.update(int(year) for year in _YEAR.findall(question))
    years.update(2000 + int(year) for year in _SHORT_FY.findall(question))

    filing_types = sorted({match.upper() for match in _FILING_TYPE.findall(question)})
    return RetrievalFilters(
        tickers=tuple(tickers),
        fiscal_years=tuple(sorted(years)),
        filing_types=tuple(filing_types),
    )


def is_empty(filters: RetrievalFilters) -> bool:
    return not (filters.tickers or filters.fiscal_years or filters.filing_types)


def relax(filters: RetrievalFilters) -> RetrievalFilters | None:
    """The next-looser filter set, or None once nothing is left to drop.

    Years go first: fiscal and calendar years disagree for Apple, Microsoft and
    NVIDIA, so a year is the filter most likely to be wrong. Company is kept
    longest because an answer about the wrong company is worse than none.
    """
    if filters.fiscal_years:
        return filters.model_copy(update={"fiscal_years": ()})
    if filters.filing_types:
        return filters.model_copy(update={"filing_types": ()})
    if filters.tickers:
        return RetrievalFilters()
    return None
