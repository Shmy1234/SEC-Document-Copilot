import pytest

from app.retrieval.query_analysis import extract_filters, is_empty, relax
from app.retrieval.schemas import RetrievalFilters


@pytest.mark.parametrize(
    ("question", "tickers", "years"),
    [
        ("What were Apple's total net sales in fiscal 2025?", ("AAPL",), (2025,)),
        ("Compare Microsoft Azure and AWS growth in FY24", ("AMZN", "MSFT"), (2024,)),
        (
            "How did NVIDIA describe export controls from fiscal 2021 through fiscal 2025?",
            ("NVDA",),
            (2021, 2022, 2023, 2024, 2025),
        ),
        ("Alphabet's YouTube ad revenue 2022-2023", ("GOOGL",), (2022, 2023)),
        ("What does the risk factors section say?", (), ()),
    ],
)
def test_extracts_companies_and_years(question, tickers, years) -> None:
    filters = extract_filters(question)
    assert filters.tickers == tickers
    assert filters.fiscal_years == years


def test_extracts_filing_type() -> None:
    assert extract_filters("In Apple's 10-K, what is...").filing_types == ("10-K",)


def test_does_not_explode_absurd_year_ranges() -> None:
    assert extract_filters("revenue 2000 to 2099").fiscal_years == (2000, 2099)


def test_relaxation_drops_year_then_type_then_company() -> None:
    filters = RetrievalFilters(tickers=("AAPL",), fiscal_years=(2025,), filing_types=("10-K",))
    steps = []
    while filters is not None:
        steps.append(filters)
        filters = relax(filters)
    assert [(f.tickers, f.fiscal_years, f.filing_types) for f in steps] == [
        (("AAPL",), (2025,), ("10-K",)),
        (("AAPL",), (), ("10-K",)),
        (("AAPL",), (), ()),
        ((), (), ()),
    ]
    assert is_empty(steps[-1])
