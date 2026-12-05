"""Re-derive section labels for chunks already in the database.

    uv run python -m ingest.backfill_sections            # dry run: report what would change
    uv run python -m ingest.backfill_sections --apply    # write labels and re-embed changed chunks

Early ingestion missed two heading styles (see `ingest.sec_html.item_heading`):
Amazon lays item headings out as tables, and Alphabet writes "ITEM 7.MANAGEMENT'S"
with no space. Chunks are stored in document order, so the labels can be rebuilt
from the stored text without the source HTML: walk each filing's chunks, start a
new section at every item heading, and rewrite the "Section: ..." line the
chunker prepends. Only chunks whose text changes are re-embedded, in small
batches with a VACUUM between them so the free-tier database does not bloat.
"""

import argparse
from dataclasses import dataclass

import sqlalchemy as sa

from app.config import settings
from app.database.engine import create_database_engine
from ingest.embeddings import count_embedding_tokens, embed_texts
from ingest.sec_html import item_heading

PREFIX = "Section: "
BATCH = 200


@dataclass(frozen=True)
class StoredChunk:
    id: str
    kind: str
    section: str | None
    text: str
    dom_path: str | None


@dataclass(frozen=True)
class Relabel:
    id: str
    section: str | None
    text: str


def _body(chunk: StoredChunk) -> str:
    """The chunk text without the "Section: ..." line the chunker added."""
    if chunk.kind == "narrative" and chunk.section:
        prefix = f"{PREFIX}{chunk.section}\n"
        if chunk.text.startswith(prefix):
            return chunk.text[len(prefix) :]
    return chunk.text


def _with_section(chunk: StoredChunk, body: str, section: str | None) -> str:
    if chunk.kind == "narrative":
        return f"{PREFIX}{section}\n{body}" if section else body
    lines = [line for line in body.split("\n") if not line.startswith(PREFIX)]
    return "\n".join([f"{PREFIX}{section}", *lines] if section else lines)


def relabel(chunks: list[StoredChunk]) -> list[Relabel]:
    """New labels for one filing's chunks, in chunk order; only those that change."""
    changes: list[Relabel] = []
    section: str | None = None
    previous_path: object = object()
    for chunk in chunks:
        body = _body(chunk)
        starts_block = chunk.dom_path is None or chunk.dom_path != previous_path
        previous_path = chunk.dom_path
        label = item_heading(body) if chunk.kind == "narrative" and starts_block else None
        if label:
            section = label[:255]
        text = _with_section(chunk, body, section)
        if section != chunk.section or text != chunk.text:
            changes.append(Relabel(chunk.id, section, text))
    return changes


def load(conn, document_id) -> list[StoredChunk]:
    rows = conn.execute(
        sa.text("""
            select id::text, kind, section, text, metadata #>> '{source_locator,dom_path}'
            from document_chunks where document_id = :id order by chunk_index"""),
        {"id": document_id},
    )
    return [StoredChunk(*row) for row in rows]


def apply(engine, changes: list[Relabel]) -> None:
    model = settings.OPENAI_EMBEDDING_MODEL
    for start in range(0, len(changes), BATCH):
        batch = changes[start : start + BATCH]
        vectors = embed_texts(
            [change.text for change in batch], model, settings.OPENAI_EMBEDDING_DIMENSIONS
        )
        with engine.begin() as conn:
            conn.execute(
                sa.text("""
                    update document_chunks set
                      section = :section, text = :text, token_count = :tokens,
                      embedding = cast(:embedding as halfvec),
                      metadata = jsonb_set(metadata, '{section_path}',
                        case when :section is null then '[]'::jsonb
                             else jsonb_build_array(:section) end)
                    where id = cast(:id as uuid)"""),
                [
                    {
                        "id": change.id,
                        "section": change.section,
                        "text": change.text,
                        "tokens": count_embedding_tokens(change.text, model),
                        "embedding": str(vector),
                    }
                    for change, vector in zip(batch, vectors, strict=True)
                ],
            )
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.execute(sa.text("vacuum document_chunks"))
        print(f"  re-embedded {start + len(batch)}/{len(changes)}")


def sync_tables(engine) -> int:
    """Table rows carry their table's section; copy it back onto the table."""
    with engine.begin() as conn:
        return conn.execute(
            sa.text("""
                update document_tables t set section = c.section
                from (select distinct on (table_id) table_id, section
                      from document_chunks where table_id is not null
                      order by table_id, chunk_index) c
                where c.table_id = t.id and t.section is distinct from c.section""")
        ).rowcount


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--apply", action="store_true", help="write changes (default: dry run)")
    args = parser.parse_args()

    engine = create_database_engine(settings.sqlalchemy_database_url)
    with engine.connect() as conn:
        documents = conn.execute(
            sa.text("select id, ticker, fiscal_year from source_documents order by 2, 3")
        ).all()
        plan = []
        for document_id, ticker, year in documents:
            chunks = load(conn, document_id)
            changes = relabel(chunks)
            new = {c.id: c.section for c in changes}
            after = [new.get(c.id, c.section) for c in chunks]
            labeled, sections = sum(map(bool, after)), len(set(after) - {None})
            print(
                f"{ticker} {year}: {len(changes)}/{len(chunks)} chunks change; "
                f"{labeled} labeled, {sections} sections"
            )
            plan.extend(changes)
    print(f"total: {len(plan)} chunks change")
    if args.apply and plan:
        apply(engine, plan)
        print(f"tables relabeled: {sync_tables(engine)}")
    engine.dispose()


if __name__ == "__main__":
    main()
