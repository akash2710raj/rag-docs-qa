"""Search the chunks for a question: by meaning, by keywords, or both.

Usage:
    python src/retrieve.py "How does Kafka split data?"
    python src/retrieve.py "spark.memory.fraction" --mode keyword
    python src/retrieve.py "What is a topic?" --source kafka --k 3
"""

import argparse
import re
import sys

import pandas as pd
from rank_bm25 import BM25Okapi

from index import CHUNKS_FILE, collection_name, get_client, load_model

CANDIDATES = 20  # how many results each method contributes to hybrid search


def tokenize(text: str) -> list[str]:
    """Lowercase words. Dotted names such as spark.executor.memory stay whole."""
    return re.findall(r"[a-z0-9_]+(?:\.[a-z0-9_]+)*", text.lower())


def keyword_search(question: str, rows: pd.DataFrame, k: int) -> list[str]:
    """Return the ids of the best BM25 matches that share at least one word."""
    documents = [tokenize(f"{r.title} {r.heading} {r.text}") for r in rows.itertuples()]
    words = tokenize(question)
    if not documents or not words:
        return []
    scores = BM25Okapi(documents).get_scores(words)
    ranked = sorted(range(len(documents)), key=lambda i: scores[i], reverse=True)
    matching = [i for i in ranked if set(words) & set(documents[i])]
    return [rows.iloc[i]["chunk_id"] for i in matching[:k]]


def vector_search(question: str, collection, model, k: int, source=None) -> list[str]:
    """Return the ids of the chunks whose meaning is closest to the question."""
    vector = model.encode(question, normalize_embeddings=True)
    where = {"source": source} if source else None
    result = collection.query(query_embeddings=[vector.tolist()], n_results=k, where=where)
    return result["ids"][0]


def fuse(rankings: list[list[str]], k: int, constant: int = 60) -> list[str]:
    """Reciprocal rank fusion: a chunk scores more the higher it ranks in each list."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for position, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1 / (constant + position)
    return sorted(scores, key=scores.get, reverse=True)[:k]


def search(question, rows, collection, model, k=5, mode="hybrid", source=None) -> pd.DataFrame:
    if source:
        rows = rows[rows["source"] == source]
    if mode == "keyword":
        ids = keyword_search(question, rows, k)
    elif mode == "vector":
        ids = vector_search(question, collection, model, k, source)
    else:
        ids = fuse(
            [
                vector_search(question, collection, model, CANDIDATES, source),
                keyword_search(question, rows, CANDIDATES),
            ],
            k,
        )
    return rows.set_index("chunk_id").loc[ids].reset_index()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("question")
    parser.add_argument("--mode", choices=["hybrid", "vector", "keyword"], default="hybrid")
    parser.add_argument("--source", choices=["spark", "kafka", "wikipedia"])
    parser.add_argument("--size", type=int, default=200)
    parser.add_argument("--overlap", type=int, default=40)
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    sys.stdout.reconfigure(errors="replace")

    chunks = pd.read_parquet(CHUNKS_FILE)
    rows = chunks[(chunks["chunk_size"] == args.size) & (chunks["overlap"] == args.overlap)]
    if rows.empty:
        print(f"No chunks with size {args.size} and overlap {args.overlap}.")
        return 1

    model = collection = None
    if args.mode != "keyword":
        model = load_model()
        collection = get_client().get_collection(
            collection_name(args.size, args.overlap), embedding_function=None
        )

    results = search(args.question, rows, collection, model, args.k, args.mode, args.source)
    if results.empty:
        print("No matching chunks.")
    for number, row in enumerate(results.itertuples(), start=1):
        preview = " ".join(row.text.split())[:240]
        print(f"\n[{number}] {row.title} > {row.heading}  ({row.source})")
        print(f"    {row.url}")
        print(f"    {preview}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
