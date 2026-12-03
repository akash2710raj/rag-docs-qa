"""Measure recall@k: how often is the passage that answers a question in the top k results?

Usage:
    python src/evaluate.py            # all chunk settings and search methods
    python src/evaluate.py --misses   # also list questions missed in the top 5 (200/40 hybrid)

Writes the table to eval/results.md. No LLM is called.
"""

import argparse
import json
import sys
from chunk import SETTINGS
from pathlib import Path

import pandas as pd

from index import CHUNKS_FILE, collection_name, get_client, load_model
from retrieve import search

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS_FILE = ROOT / "eval" / "questions.json"
RESULTS_FILE = ROOT / "eval" / "results.md"
MODES = ["keyword", "vector", "hybrid"]
KS = [1, 3, 5]


def normalise(text: str) -> str:
    return " ".join(text.lower().split())


def is_relevant(url: str, text: str, item: dict) -> bool:
    """The chunk comes from the right page and contains one of the expected passages."""
    if item["page"].lower() not in url.lower():
        return False
    return any(normalise(answer) in normalise(text) for answer in item["answers"])


def first_relevant_rank(results: pd.DataFrame, item: dict) -> int | None:
    for rank, row in enumerate(results.itertuples(), start=1):
        if is_relevant(row.url, row.text, item):
            return rank
    return None


def recall_at(ranks: list[int | None], k: int) -> float:
    return sum(rank is not None and rank <= k for rank in ranks) / len(ranks)


def answerable(rows: pd.DataFrame, item: dict) -> bool:
    """Is there any chunk at all that counts as correct for this setting?"""
    return any(is_relevant(row.url, row.text, item) for row in rows.itertuples())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--misses", action="store_true")
    args = parser.parse_args()

    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    chunks = pd.read_parquet(CHUNKS_FILE)
    model = load_model()
    client = get_client()

    header = ["size / overlap", "method", *[f"recall@{k}" for k in KS]]
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    notes, misses = [], []

    for size, overlap in SETTINGS:
        rows = chunks[(chunks["chunk_size"] == size) & (chunks["overlap"] == overlap)]
        collection = client.get_collection(collection_name(size, overlap), embedding_function=None)
        for item in questions:
            if not answerable(rows, item):
                notes.append(f"{size}/{overlap}: no chunk holds the answer to: {item['question']}")
        for mode in MODES:
            ranks = [
                first_relevant_rank(
                    search(item["question"], rows, collection, model, max(KS), mode), item
                )
                for item in questions
            ]
            scores = [f"{recall_at(ranks, k):.2f}" for k in KS]
            lines.append("| " + " | ".join([f"{size} / {overlap}", mode, *scores]) + " |")
            if (size, overlap, mode) == (200, 40, "hybrid"):
                misses = [q["question"] for q, r in zip(questions, ranks, strict=True) if not r]

    table = "\n".join(lines)
    text = f"# Retrieval results ({len(questions)} questions)\n\n{table}\n"
    if notes:
        text += "\n## Answers split across chunks\n\n" + "\n".join(f"- {n}" for n in notes) + "\n"
    RESULTS_FILE.write_text(text, encoding="utf-8")
    print(text)
    if args.misses:
        print("Missed in the top 5 (200/40, hybrid):")
        print("\n".join(f"  - {m}" for m in misses) or "  none")
    print(f"Saved to {RESULTS_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
