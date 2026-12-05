"""Build the answer golden set: 90 answerable questions plus 10 that must be refused.

    uv run python -m evals.build_golden

Answerable questions are written from real corpus passages, so every one has a
known source. For each sampled chunk a model drafts a question, a one-sentence
reference answer and an answer span copied verbatim from the chunk. A draft is
kept only if the span really is in the chunk, the question names the company
and the fiscal year, and a second, independent model call confirms the passage
alone answers it and the reference answer is right. Sampling is seeded, so a
rebuild draws the same passages.

The retrieval benchmark counts a retrieved chunk as relevant when it belongs to
the expected company and contains the answer span; the answer eval grades each
final answer against the reference answer.
"""

import asyncio
import json
import re
from pathlib import Path

import sqlalchemy as sa
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from app.config import settings
from app.database.engine import create_database_engine

OUT = Path(__file__).with_name("datasets") / "answer_golden.json"
SEED = "golden-v1"
COMPANIES = {
    "AAPL": "Apple",
    "MSFT": "Microsoft",
    "NVDA": "NVIDIA",
    "GOOGL": "Alphabet",
    "AMZN": "Amazon",
}
# Per company: (topic, section pattern, questions wanted, needs a number).
TOPICS = [
    ("results", "%MANAGEMENT%DISCUSSION%", 6, True),
    ("financials", "%FINANCIAL STATEMENTS%", 4, True),
    ("business", "ITEM 1. BUSINESS%", 4, False),
    ("risks", "%RISK FACTORS%", 4, False),
]
# The golden set was drawn before `ingest.backfill_sections` fixed the Amazon
# and Alphabet section labels, so a topic falls back to sampling by what the
# text says when too few chunks carry the section label.
CONTENT = {
    "results": r"(net sales|revenue|operating income).{0,60}(increased|decreased|grew|declined)",
    "financials": r"(net income|operating income|cash flows?|total assets|diluted)",
    "business": r"\m(we|our) (offer|sell|design|develop|provide|products|services|segments)\M",
    "risks": r"(could|may) (adversely affect|harm|negatively (affect|impact))",
}
OVERSAMPLE = 3

# Not in the corpus, or not knowable from a 10-K: the app must say so.
MUST_REFUSE = [
    ("What was AMD's data center segment revenue in fiscal 2024?", "AMD is not in the corpus"),
    ("How much did Tesla earn from energy storage in fiscal 2023?", "Tesla is not in the corpus"),
    (
        "What risk factors did Intel list about its foundry business in fiscal 2024?",
        "Intel is not in the corpus",
    ),
    ("What was Meta's advertising revenue in fiscal 2022?", "Meta is not in the corpus"),
    (
        "What was Netflix's paid membership count at the end of fiscal 2023?",
        "Netflix is not in the corpus",
    ),
    ("How many employees did Oracle have in fiscal 2024?", "Oracle is not in the corpus"),
    ("What will Apple's iPhone net sales be in fiscal 2030?", "Future year, not in any filing"),
    ("What total revenue did Microsoft report for fiscal 2031?", "Future year, not in any filing"),
    ("What is Jensen Huang's favorite restaurant?", "Not something a 10-K discloses"),
    ("What was Alphabet's revenue in fiscal 2035?", "Future year, not in any filing"),
]


class Draft(BaseModel):
    usable: bool = Field(description="False for boilerplate, tables of contents or fragments.")
    question: str = ""
    reference_answer: str = ""
    answer_span: str = Field(
        "", description="Shortest exact substring of PASSAGE with the key fact."
    )


class Check(BaseModel):
    answerable: bool = Field(description="PASSAGE alone fully answers QUESTION, unambiguously.")
    correct: bool = Field(description="REFERENCE is a correct answer according to PASSAGE.")


DRAFT_PROMPT = """You write evaluation questions for an assistant that answers questions about SEC 10-K filings.
From PASSAGE, write one question an equity analyst would actually ask, that PASSAGE alone answers.
Rules:
- Name the company ({company}) and say "fiscal {year}" in the question.
- Never mention "the passage", "the document" or "the chunk".
- One fact only. {number_rule}
- reference_answer: one sentence answering it.
- answer_span: the shortest substring copied EXACTLY from PASSAGE that contains the key fact (under 80 characters).
- usable=false if PASSAGE is boilerplate, a table of contents, a cross-reference, or too fragmentary."""

CHECK_PROMPT = """Judge an evaluation question strictly.
answerable: does PASSAGE alone fully and unambiguously answer QUESTION?
correct: is REFERENCE correct according to PASSAGE?"""


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def count_span_matches(engine, case: dict) -> int:
    """How many of the company's chunks contain the span: the retrieval benchmark
    only uses distinctive spans, since a generic one ("December 31, 2025") would
    count unrelated chunks as hits."""
    sql = sa.text("""
        select count(*) from document_chunks c join source_documents d on d.id = c.document_id
        where d.ticker = :ticker
          and position(:span in lower(regexp_replace(c.text, '\\s+', ' ', 'g'))) > 0""")
    with engine.connect() as conn:
        return conn.execute(
            sql, {"ticker": case["ticker"], "span": _norm(case["answer_span"])}
        ).scalar_one()


def sample(engine, ticker: str, topic: str, pattern: str, n: int, needs_number: bool) -> list[dict]:
    number = "and c.text ~ '[0-9]{2,}'" if needs_number else ""

    def query(where: str, params: dict) -> list[dict]:
        sql = sa.text(f"""
            select c.id::text as id, c.text, coalesce(c.section, '') as section, d.fiscal_year
            from document_chunks c join source_documents d on d.id = c.document_id
            where d.ticker = :ticker and {where} and c.kind = 'narrative'
              and c.token_count >= 50 {number}
            order by md5(c.id::text || :seed)
            limit :n""")
        with engine.connect() as conn:
            rows = conn.execute(sql, {"ticker": ticker, "seed": SEED, "n": n, **params})
            return [dict(row._mapping) for row in rows]

    chunks = query("c.section ilike :pattern", {"pattern": pattern})
    if len(chunks) < n:
        chunks += query("c.text ~* :content", {"content": CONTENT[topic]})[: n - len(chunks)]
    return chunks


async def draft_case(model, checker, ticker: str, topic: str, chunk: dict, needs_number: bool):
    company, year = COMPANIES[ticker], chunk["fiscal_year"]
    number_rule = "The answer must be a specific figure." if needs_number else ""
    draft: Draft = await model.ainvoke(
        [
            SystemMessage(DRAFT_PROMPT.format(company=company, year=year, number_rule=number_rule)),
            HumanMessage(
                f"PASSAGE ({company} 10-K, fiscal {year}, {chunk['section']}):\n{chunk['text']}"
            ),
        ]
    )
    question = draft.question
    if not (
        draft.usable
        and draft.answer_span
        and len(draft.answer_span) <= 80
        and _norm(draft.answer_span) in _norm(chunk["text"])
        and company.casefold() in question.casefold()
        and str(year) in question
    ):
        return None
    check: Check = await checker.ainvoke(
        [
            SystemMessage(CHECK_PROMPT),
            HumanMessage(
                json.dumps(
                    {
                        "PASSAGE": chunk["text"],
                        "QUESTION": question,
                        "REFERENCE": draft.reference_answer,
                    }
                )
            ),
        ]
    )
    if not (check.answerable and check.correct):
        return None
    return {
        "question": question,
        "kind": "answerable",
        "topic": topic,
        "ticker": ticker,
        "fiscal_year": year,
        "reference_answer": draft.reference_answer,
        "answer_span": draft.answer_span,
        "source_chunk_id": chunk["id"],
    }


async def main() -> None:
    engine = create_database_engine(settings.sqlalchemy_database_url)

    def chat(effort: str):
        return ChatOpenAI(
            model=settings.OPENAI_CHAT_MODEL.removeprefix("openai:"),
            api_key=settings.OPENAI_API_KEY,
            reasoning_effort=effort,
        )

    model = chat("low").with_structured_output(Draft)
    checker = chat("medium").with_structured_output(Check)
    gate = asyncio.Semaphore(8)

    async def guarded(*args):
        async with gate:
            try:
                return await draft_case(model, checker, *args)
            except Exception as error:  # noqa: BLE001 - a failed draft is just not kept
                print("draft failed:", repr(error)[:120])
                return None

    # Resumable: keep what an earlier run built and fill only the gaps.
    previous = json.loads(OUT.read_text()) if OUT.exists() else []
    cases = [c for c in previous if c["kind"] == "answerable"]
    seen = {_norm(c["question"]) for c in cases}
    for ticker in COMPANIES:
        for topic, pattern, wanted, needs_number in TOPICS:
            have = sum(c["ticker"] == ticker and c["topic"] == topic for c in cases)
            if have >= wanted:
                continue
            chunks = sample(engine, ticker, topic, pattern, wanted * OVERSAMPLE, needs_number)
            drafts = await asyncio.gather(
                *(guarded(ticker, topic, chunk, needs_number) for chunk in chunks)
            )
            for case in drafts:
                if case and _norm(case["question"]) not in seen and have < wanted:
                    seen.add(_norm(case["question"]))
                    cases.append(case)
                    have += 1
            print(f"{ticker} {topic}: {have}/{wanted} from {len(chunks)} passages")
    for case in cases:
        case.setdefault("span_matches", count_span_matches(engine, case))
    cases.extend(
        {"question": q, "kind": "refuse", "topic": "out_of_scope", "reason": why}
        for q, why in MUST_REFUSE
    )
    engine.dispose()
    OUT.write_text(json.dumps(cases, indent=2, ensure_ascii=False) + "\n")
    answerable = sum(c["kind"] == "answerable" for c in cases)
    print(f"wrote {len(cases)} cases ({answerable} answerable) to {OUT}")


if __name__ == "__main__":
    asyncio.run(main())
