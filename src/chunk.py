"""Split the parsed pages into chunks of several sizes, with and without overlap.

Usage:
    python src/chunk.py

Reads data/parsed/*.json and writes data/chunks.parquet.
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PARSED_DIR = ROOT / "data" / "parsed"
OUT_FILE = ROOT / "data" / "chunks.parquet"

# (chunk size in words, overlap in words)
SETTINGS = [(100, 0), (100, 20), (200, 0), (200, 40), (400, 0), (400, 80)]
MIN_TAIL = 20  # a leftover with fewer new words than this joins the previous chunk


def split_text(text: str, size: int, overlap: int) -> list[str]:
    """Cut text into pieces of about `size` words.

    Each piece after the first starts with the last `overlap` words of the one before.
    A tiny leftover is added to the last piece, which may then be slightly longer.
    The original spacing is kept, so code keeps its line breaks.
    """
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("need size > 0 and 0 <= overlap < size")
    words = list(re.finditer(r"\S+", text))
    min_tail = min(MIN_TAIL, size // 5)
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + size, len(words))
        if len(words) - end < min_tail:
            end = len(words)
        chunks.append(text[words[start].start() : words[end - 1].end()])
        if end == len(words):
            break
        start = end - overlap
    return chunks


def chunk_page(name: str, page: dict, size: int, overlap: int) -> list[dict]:
    """Chunk one page. A chunk never crosses a section boundary."""
    rows = []
    for section_number, section in enumerate(page["sections"]):
        for part, text in enumerate(split_text(section["text"], size, overlap)):
            rows.append(
                {
                    "chunk_id": f"{name}-{size}-{overlap}-{section_number}-{part}",
                    "source": page["source"],
                    "url": page["url"],
                    "title": page["title"],
                    "heading": section["heading"],
                    "text": text,
                    "words": len(text.split()),
                    "chunk_size": size,
                    "overlap": overlap,
                    "fetched_at": page["fetched_at"],
                }
            )
    return rows


def main() -> int:
    files = sorted(PARSED_DIR.glob("*.json"))
    if not files:
        print("No parsed pages found. Run: python src/parse.py")
        return 1
    pages = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in files}

    rows = []
    for size, overlap in SETTINGS:
        for name, page in pages.items():
            rows.extend(chunk_page(name, page, size, overlap))
    table = pd.DataFrame(rows)
    table.to_parquet(OUT_FILE, index=False)

    summary = table.groupby(["chunk_size", "overlap"])["words"].agg(
        chunks="count", average="mean", shortest="min", longest="max"
    )
    print(summary.round(0).astype(int).to_string())
    print(f"\nSaved {len(table)} chunks from {len(pages)} pages to {OUT_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
