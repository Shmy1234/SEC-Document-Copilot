from ingest.backfill_sections import Relabel, StoredChunk, relabel


def chunk(id, text, section=None, kind="narrative", dom="/a"):
    return StoredChunk(id=id, kind=kind, section=section, text=text, dom_path=dom)


def test_relabels_from_item_headings_and_rewrites_the_section_line() -> None:
    chunks = [
        chunk("1", "Cover page", dom="/0"),
        chunk("2", "ITEM 7.MANAGEMENT'S DISCUSSION", dom="/1"),
        chunk("3", "Revenues grew.", dom="/2"),
        chunk("4", "Headers: Year | Revenue\nRow: 2024 | 350", kind="table", dom="/3"),
    ]
    label = "ITEM 7. MANAGEMENT'S DISCUSSION"

    assert relabel(chunks) == [
        Relabel("2", label, f"Section: {label}\nITEM 7.MANAGEMENT'S DISCUSSION"),
        Relabel("3", label, f"Section: {label}\nRevenues grew."),
        Relabel("4", label, f"Section: {label}\nHeaders: Year | Revenue\nRow: 2024 | 350"),
    ]


def test_replaces_a_wrong_label_and_leaves_correct_chunks_alone() -> None:
    chunks = [
        chunk(
            "1",
            "Section: ITEM 1C. CYBERSECURITY\nITEM 1C. CYBERSECURITY",
            "ITEM 1C. CYBERSECURITY",
            dom="/0",
        ),
        chunk(
            "2",
            "Section: ITEM 1C. CYBERSECURITY\nWe run a security program.",
            "ITEM 1C. CYBERSECURITY",
            dom="/1",
        ),
        chunk(
            "3",
            "Section: ITEM 1C. CYBERSECURITY\nITEM 2.PROPERTIES",
            "ITEM 1C. CYBERSECURITY",
            dom="/2",
        ),
    ]

    changes = relabel(chunks)

    assert [c.id for c in changes] == ["3"]
    assert changes[0].text == "Section: ITEM 2. PROPERTIES\nITEM 2.PROPERTIES"


def test_only_the_first_chunk_of_a_block_can_start_a_section() -> None:
    chunks = [
        chunk("1", "Section: Item 1. Business\nItem 1. Business", "Item 1. Business", dom="/0"),
        chunk(
            "2", "Section: Item 1. Business\nLong paragraph part one", "Item 1. Business", dom="/1"
        ),
        chunk(
            "3",
            "Section: Item 1. Business\nItem 2. continues mid-block",
            "Item 1. Business",
            dom="/1",
        ),
    ]

    assert relabel(chunks) == []
