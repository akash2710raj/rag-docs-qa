import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from chunk import chunk_page, split_text

TEXT = " ".join(f"w{i}" for i in range(25))


def test_without_overlap_every_word_appears_once():
    chunks = split_text(TEXT, size=10, overlap=0)
    assert [len(c.split()) for c in chunks] == [10, 10, 5]
    assert " ".join(chunks) == TEXT


def test_overlap_repeats_the_end_of_the_previous_chunk():
    chunks = split_text(TEXT, size=10, overlap=3)
    assert chunks[1].split()[:3] == chunks[0].split()[-3:]
    assert chunks[-1].split()[-1] == "w24"


def test_tiny_leftover_joins_the_previous_chunk():
    text = " ".join(f"w{i}" for i in range(21))
    chunks = split_text(text, size=10, overlap=0)
    assert [len(c.split()) for c in chunks] == [10, 11]


def test_short_and_empty_text():
    assert split_text("one two", size=10, overlap=3) == ["one two"]
    assert split_text("", size=10, overlap=3) == []


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValueError):
        split_text(TEXT, size=10, overlap=10)


def test_chunks_stay_inside_their_section_and_ids_are_unique():
    page = {
        "source": "kafka",
        "url": "https://example.org",
        "title": "T",
        "fetched_at": "2026-12-03",
        "sections": [{"heading": "A", "text": TEXT}, {"heading": "B", "text": "only b"}],
    }
    rows = chunk_page("page", page, size=10, overlap=0)
    assert [r["heading"] for r in rows] == ["A", "A", "A", "B"]
    assert len({r["chunk_id"] for r in rows}) == len(rows)
