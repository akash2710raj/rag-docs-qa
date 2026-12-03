# rag-docs-qa

A Q&A app that answers questions about Apache Spark, Databricks and Kafka from their public documentation, with source citations. Built to learn vector search properly and to measure retrieval quality, not just demo it.

## Architecture (local version, in progress)

![Architecture](docs/architecture.png)

Details and decisions are in the [design document](docs/design.md).

## Planned architecture on Databricks

```
Docs (PDF/HTML) + Wikipedia pages
        -> Unity Catalog Volume (Auto Loader)
        -> parse + chunk -> Delta table (Change Data Feed on)
        -> Databricks Vector Search (Delta Sync index)
        -> Gemini via Model Serving external endpoint
        -> Streamlit app with citations
```

Fallback if Vector Search is unavailable: FAISS or Chroma locally.

## Weekly checklist

- [ ] **Week 1:** Embeddings and cosine similarity by hand in a notebook; ingest files to a Volume with Auto Loader
- [ ] **Week 2:** Parse and chunk (3 chunk sizes, with and without overlap); write chunk table to Delta with metadata (source, page, date)
- [ ] **Week 3:** Create Vector Search Delta Sync index; query by hand, metadata filters, hybrid search; notes on where retrieval fails
- [ ] **Week 4:** Gemini through external-model endpoint; Streamlit app; 15 test questions and recall@k table; final README

## Results

_To be added: recall@k table across chunk sizes._

## Project layout

```
notebooks/   exploration and pipeline notebooks
src/         reusable code
tests/
docs/        diagrams and notes
```

## Security

No keys in this repo. Secrets come from Databricks secret scopes or environment variables.
