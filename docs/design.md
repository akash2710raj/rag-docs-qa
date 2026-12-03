# rag-docs-qa: design document

Status: draft. Week 1 code is written; Weeks 2 to 4 are planned.

## 1. Problem

Documentation for Apache Spark, Kafka and Databricks is spread across many pages. This app answers questions about them in plain language and shows which page each answer came from.

The second goal is to **measure** retrieval quality, not only to demo it.

## 2. Goals and non-goals

**Goals**
- Answer questions using only the collected documents, with source links
- Compare chunk sizes and overlap using recall@k on a fixed set of 15 questions
- Run on free tools, on a laptop with CPU only
- Keep the design easy to move to Databricks

**Non-goals (for now)**
- Covering all of the Spark, Kafka or Databricks documentation
- User accounts, hosting or production scale
- Training or fine-tuning a model
- Paid APIs

## 3. Architecture

![Architecture and plan](architecture.png)

```
BUILD THE INDEX (run when documents change)

  Web pages --> ingest --> data/raw/*.html + manifest.json
                  |
                parse  --> clean text
                  |
                chunk  --> data/chunks.parquet
                  |
                embed  --> ChromaDB (vectors + metadata)  and  BM25 keyword index

ANSWER A QUESTION (every request)

  Question --> embed --> search (vector + keyword) --> top k chunks
                                                          |
                              Streamlit <-- answer + sources <-- LLM
```

## 4. Components

| Component | File | What it does | Tool | Status |
|---|---|---|---|---|
| Ingest | `src/ingest.py` | Downloads pages and records source, URL, date, word count | requests | Written |
| Parse | `src/parse.py` | Removes menus, footers and scripts; keeps headings and text | BeautifulSoup | Week 2 |
| Chunk | `src/chunk.py` | Splits text into chunks and attaches metadata | Own code | Week 2 |
| Embed and index | `src/index.py` | Turns chunks into vectors and stores them | sentence-transformers, ChromaDB | Week 3 |
| Retrieve | `src/retrieve.py` | Vector search, metadata filters, hybrid search | ChromaDB, rank-bm25 | Week 3 |
| Generate | `src/generate.py` | Builds the prompt and calls the LLM | Ollama, then Gemini or Groq | Week 4 |
| App | `app.py` | Question box, answer, source list | Streamlit | Week 4 |
| Evaluate | `src/evaluate.py` | Computes recall@k for each chunk setting | Own code | Week 4 |

## 5. Data

**Sources:** 8 public pages today (4 Spark, 1 Kafka, 3 Wikipedia). Kafka coverage is thin and the Spark SQL page is short, so more pages are needed before evaluation. There is no Databricks product documentation yet, only the Wikipedia page.

**Chunk table (planned)**

| Column | Meaning |
|---|---|
| `chunk_id` | Unique and stable for the same input |
| `source` | spark, kafka or wikipedia |
| `url` | Page the text came from, used for citations |
| `title` | Page or section heading |
| `text` | Chunk content |
| `chunk_size` | Target size in words |
| `overlap` | Words shared with the previous chunk |
| `fetched_at` | Download date |

`data/` is not committed to Git. Anyone can rebuild it by running the scripts.

## 6. Key decisions

| Decision | Choice | Reason | Trade-off |
|---|---|---|---|
| Where it runs | Local first | Free and quick to iterate | Databricks parts are added later |
| Embedding model | `all-MiniLM-L6-v2` | Free, small, runs on CPU | It truncates long input (256 word pieces by default), so large chunks are only partly embedded |
| Vector store | ChromaDB | Local, supports metadata filters | Not built for large scale |
| Chunking | Own code | Learning goal, and full control for experiments | More code to test |
| Search | Vector plus BM25 | Keyword search helps with exact names such as config keys | Two indexes to keep in step |
| LLM | Behind one `generate()` function | Providers can be swapped and compared | Small local models give weaker answers |

## 7. Evaluation

1. Write 15 questions, and for each note the page and passage that answers it.
2. Build an index for each setting: chunk sizes of about 100, 200 and 400 words, with and without overlap.
3. Measure **recall@k** (k = 1, 3, 5): the share of questions where the right passage is in the top k results.
4. Compare vector search with hybrid search.
5. Publish the table in the README, with notes on the questions that failed.

Because of the truncation limit in section 6, the 400-word setting is expected to lose information, and 200-word chunks of technical text may be cut slightly too. Check this by counting tokens, and consider a model that accepts longer input.

## 8. Answer rules

- Answer only from the retrieved chunks
- Say "I don't know" when the chunks don't contain the answer
- List the source URLs under every answer

## 9. Plan

| Week | Work | Done when |
|---|---|---|
| 1 | Setup, embeddings by hand, ingestion | Notebook and script run (code written) |
| 2 | Parse and chunk | Chunk table exists for every setting; tests pass |
| 3 | Index and retrieve | Queries return sensible chunks; failure notes written |
| 4 | LLM, app, evaluation | App answers with sources; recall@k table in README |
| Later | Databricks version | Volume and Auto Loader, Delta table, Vector Search, Model Serving |

## 10. Differences from the README

The README describes the Databricks target. This document builds a local version first:

| README | Local version |
|---|---|
| Unity Catalog Volume and Auto Loader | `data/raw/` and `ingest.py` |
| Delta table with Change Data Feed | Parquet file |
| Databricks Vector Search | ChromaDB |
| Gemini through Model Serving | Ollama, then Gemini or Groq directly |
| PDF and HTML sources | HTML only for now |

## 11. Risks

| Risk | Response |
|---|---|
| Page layouts differ and parsing misses text | Inspect parsed output per source; add tests |
| Websites change or block downloads | Keep downloaded copies; record the fetch date |
| Free LLM limits change | Keep Ollama as the fallback |
| Laptop is too slow for a local LLM | Use a smaller model or a hosted free tier |
| Model makes up answers | Strict prompt, show sources, include unanswerable test questions |

## 12. Open questions

- Which second LLM provider: Gemini or Groq?
- Which extra Kafka and Databricks pages to add?
- Is a Databricks workspace with Vector Search available later?
