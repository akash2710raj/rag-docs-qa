# rag-docs-qa

A question and answer app for Apache Spark, Apache Kafka and Databricks, built on public web pages. It finds the relevant passages, asks an LLM to answer **only from those passages**, and shows the sources. Retrieval quality is **measured**, not only demonstrated.

![The app answering a question, with its sources](docs/app_screenshot.png)

## Architecture

![Architecture](docs/architecture.png)

## How it works

1. **Ingest:** download public pages and record the source URL and date
2. **Parse:** keep the main text, grouped under its headings
3. **Chunk:** split into 100, 200 and 400 words, with and without overlap
4. **Index:** embed each chunk with `all-MiniLM-L6-v2` and store it in ChromaDB
5. **Retrieve:** vector search, BM25 keyword search, or both combined with reciprocal rank fusion
6. **Answer:** Gemini writes an answer from the top chunks, cites them, or says it doesn't know
7. **Evaluate:** recall@k on 15 questions

| Part | Tool |
|---|---|
| Language | Python 3.12 |
| Embeddings | sentence-transformers (local, CPU) |
| Vector database | ChromaDB |
| Keyword search | rank-bm25 |
| LLM | Gemini API (free tier); Ollama is supported in code but has not been tested |
| App | Streamlit |
| Tests and lint | pytest, ruff |

## Quick start

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\ingest.py
.\.venv\Scripts\python.exe src\parse.py
.\.venv\Scripts\python.exe src\chunk.py
.\.venv\Scripts\python.exe src\index.py
```

Create a `.env` file with `GEMINI_API_KEY=your_key`, then start the app:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

See the [runbook](docs/runbook.md) for daily use and troubleshooting.

## Results

Recall@k is the share of the 15 questions where a passage containing the answer is in the top k results. Hybrid search:

| Chunk size / overlap (words) | recall@1 | recall@3 | recall@5 |
|---|---|---|---|
| 100 / 0 | 0.67 | 0.87 | 0.93 |
| 100 / 20 | 0.60 | 0.93 | 0.93 |
| 200 / 0 | 0.53 | 1.00 | 1.00 |
| 200 / 40 (app default) | 0.60 | 0.87 | 1.00 |
| 400 / 0 | 0.53 | 0.93 | 1.00 |
| 400 / 80 | 0.53 | 0.93 | 1.00 |

Range of recall@5 across the six settings: keyword 0.80 to 0.93, vector 0.80 to 1.00, hybrid 0.93 to 1.00. All numbers are in [eval/results.md](eval/results.md).

**Read these with care.** Fifteen questions is a small set, so one question moves a score by about 0.07. The questions were drafted after reading the pages, which can make them easier than real user questions. No chunk setting is a clear winner.

## What I learned

- **The right passage is often not first.** recall@1 is about 0.5 to 0.7, so the LLM receives 5 chunks.
- **Vector search always returns something,** even for "How do I cook rice?". The prompt tells the model to say it doesn't know.
- **A fix that helps one query can hurt others.** Removing stop words improved one keyword search but made two hybrid questions worse, so I reverted it. See the [retrieval notes](docs/retrieval_notes.md).
- **Hosted models can be busy.** Requests are retried on errors 429, 500 and 503.

## Limitations

- Only 8 pages. Kafka coverage is thin, and there is no Delta Lake or Databricks product documentation.
- No minimum similarity score, so unrelated chunks still reach the LLM.
- Answer quality is not measured, only retrieval.
- The embedding model reads about 256 word pieces, so the end of long chunks is not embedded.
- With Gemini, the question and retrieved chunks are sent to Google.

## Next steps

- Add more documentation and more questions, including unanswerable ones
- Try reranking, and a longer-input embedding model
- Move to Databricks: Volume with Auto Loader, Delta table with Change Data Feed, Vector Search Delta Sync index, Model Serving

## Project layout

```
app.py       Streamlit app
src/         ingest, parse, chunk, index, retrieve, generate, evaluate
tests/       unit tests
eval/        test questions and results
notebooks/   embeddings and cosine similarity by hand
docs/        design, runbook, retrieval notes, tooling
data/        created locally, not committed
```

## Security

No keys in this repo. The API key is read from `.env`, which Git ignores.

## Sources

Content is downloaded from the Apache Spark and Apache Kafka websites and Wikipedia when you run the pipeline. It is not stored in this repo.
