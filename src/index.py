"""Embed every chunk and store it in ChromaDB, one collection per chunk setting.

Usage:
    python src/index.py

Reads data/chunks.parquet and writes the vector database to data/chroma/.
"""

import os
import sys
from pathlib import Path

import chromadb
import pandas as pd
from chromadb.config import Settings

ROOT = Path(__file__).resolve().parents[1]
CHUNKS_FILE = ROOT / "data" / "chunks.parquet"
CHROMA_DIR = ROOT / "data" / "chroma"
MODEL_NAME = "all-MiniLM-L6-v2"

METADATA_COLUMNS = ["source", "url", "title", "heading", "fetched_at"]


def load_model():
    # Keep the model cache next to the project folder, not in the user profile.
    os.environ.setdefault("HF_HOME", str(ROOT.parent / ".hf-cache"))
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME)


def get_client(path: Path = CHROMA_DIR):
    return chromadb.PersistentClient(path=str(path), settings=Settings(anonymized_telemetry=False))


def collection_name(size: int, overlap: int) -> str:
    return f"chunks_{size}_{overlap}"


def text_to_embed(row) -> str:
    """Put the page and section names in front, so short chunks keep their context."""
    return f"{row['title']} - {row['heading']}\n{row['text']}"


def build_collection(client, model, rows: pd.DataFrame, name: str) -> int:
    if name in [c.name for c in client.list_collections()]:
        client.delete_collection(name)  # rebuild from scratch, so nothing stale remains
    collection = client.create_collection(
        name, metadata={"hnsw:space": "cosine"}, embedding_function=None
    )
    texts = [text_to_embed(row) for _, row in rows.iterrows()]
    vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    collection.add(
        ids=rows["chunk_id"].tolist(),
        embeddings=vectors.tolist(),
        documents=rows["text"].tolist(),
        metadatas=rows[METADATA_COLUMNS].to_dict("records"),
    )
    return collection.count()


def main() -> int:
    if not CHUNKS_FILE.exists():
        print("No chunks found. Run: python src/chunk.py")
        return 1
    chunks = pd.read_parquet(CHUNKS_FILE)
    model = load_model()
    client = get_client()
    for (size, overlap), rows in chunks.groupby(["chunk_size", "overlap"]):
        name = collection_name(size, overlap)
        print(f"{name:16} {build_collection(client, model, rows, name):5} chunks", flush=True)
    print(f"\nVector database saved in {CHROMA_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
