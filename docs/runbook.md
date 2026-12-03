# Runbook: rag-docs-qa

How to set up, run, update and fix the project. Commands are for PowerShell, run from the project folder.

```powershell
cd D:\projects\rag-docs-qa
```

## 1. First-time setup

Needed once per machine or fresh clone.

| Step | Command | Expected |
|---|---|---|
| Check Python | `py -3.12 --version` | `Python 3.12.x` |
| Create environment | `py -3.12 -m venv .venv` | a `.venv` folder |
| Install libraries | `.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt` | `Successfully installed ...` (takes a while) |

Then create a file named `.env` in the project folder:

```
GEMINI_API_KEY=your_key
```

Get the key from https://aistudio.google.com. Never commit it, share it or paste it into a chat.

Optional lines in `.env`:

| Setting | Default | Use |
|---|---|---|
| `GEMINI_MODEL` | `gemini-flash-latest` | choose another model |
| `LLM_PROVIDER` | `gemini` | set to `ollama` for a local model (untested; needs Ollama installed) |
| `OLLAMA_MODEL` | `llama3.2` | local model name |

The embedding model is cached in `.hf-cache`, next to the project folder.

## 2. Build the data

Run in this order. `data/` is not in Git, so a fresh clone needs all four.

| # | Command | Creates | Expected |
|---|---|---|---|
| 1 | `.\.venv\Scripts\python.exe src\ingest.py` | `data/raw/` | `8/8 pages available` |
| 2 | `.\.venv\Scripts\python.exe src\parse.py` | `data/parsed/` | `Parsed 8 pages` |
| 3 | `.\.venv\Scripts\python.exe src\chunk.py` | `data/chunks.parquet` | about 1085 chunks |
| 4 | `.\.venv\Scripts\python.exe src\index.py` | `data/chroma/` | 6 collections |

Counts change if the web pages change.

## 3. Daily use

**Start the app**

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.headless true
```

Open http://localhost:8501. Stop it with **Ctrl+C**. Restart it after changing code.

**Ask from the terminal**

```powershell
.\.venv\Scripts\python.exe src\generate.py "How does Kafka split data?"
```

**Search only (no LLM, no quota used)**

```powershell
.\.venv\Scripts\python.exe src\retrieve.py "What is a topic?" --mode hybrid --source kafka --k 3
```

## 4. Check quality

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check app.py src tests
.\.venv\Scripts\python.exe src\evaluate.py --misses
```

Expected: `23 passed`, `All checks passed!`, and a recall table saved to `eval/results.md`. If the results change, update the table and the text under it in `README.md`.

## 5. Common changes

**Add a page**
1. Add a line to `PAGES` in `src/ingest.py`: `"name": ("source", "https://...")`
2. Run the four build commands in section 2
3. Run the evaluation
4. A new kind of source also needs a selector in `CONTENT_SELECTORS` (`src/parse.py`) and a `--source` choice (`src/retrieve.py`)

**Remove a page:** delete its line from `PAGES`, delete the `data/` folder, then rebuild.

**Refresh page content:** `src\ingest.py --force`, then build commands 2 to 4.

**Change chunk sizes:** edit `SETTINGS` in `src/chunk.py`, then build commands 3 and 4. The app default and the evaluation report assume 200 / 40 exists.

**Add a test question:** add an entry to `eval/questions.json`. The `answers` text must appear exactly on the page.

## 6. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `LLM returned error 503` | model is busy | wait and retry, or set another `GEMINI_MODEL` |
| `error 429` | free-tier limit reached | wait, then retry |
| `error 404` | model name not available | `src\generate.py --list-models` |
| `error 400` or `403` | key wrong, deleted or restricted | check `.env`, or create a new key |
| `GEMINI_API_KEY is missing` | no `.env`, or wrong folder | create `.env` in the project folder |
| `No data yet` or `No chunks found` | data not built | section 2 |
| `HF_TOKEN` warning | not signed in to Hugging Face | harmless |
| Model download or HF connection error | offline | connect once; afterwards `$env:HF_HUB_OFFLINE = "1"` |
| `ModuleNotFoundError` | wrong Python | use `.\.venv\Scripts\python.exe` |
| `current directory is not a git repository` | wrong folder | `cd` into the project |
| App port already in use | an old app is still running | stop it, or add `--server.port 8502` |

## 7. Save work to GitHub

```powershell
git status
git add <files>
git commit -m "what changed"
git push
```

Before committing, check that `git status` does not list `.env`.

## 8. If a key is exposed

1. Delete the key in AI Studio
2. Create a new key
3. Replace it in `.env`
4. If it was ever committed, deleting the file is not enough, because it stays in Git history. Revoking the key is what protects you.
