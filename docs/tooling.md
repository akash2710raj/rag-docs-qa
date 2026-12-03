# Tooling choices for rag-docs-qa

Every tool the project needs, the options considered, and what I picked. The goal is to stay on **free** tools wherever possible. Free-tier limits change, so check each provider's site before relying on one.

| # | Need | Options | Pick | Why |
|---|------|---------|------|-----|
| 1 | IDE / editor | VS Code, PyCharm, Spyder, Jupyter Lab | **VS Code** | Free, handles notebooks, terminal and Git in one place |
| 2 | Language | Python, Scala, Java | **Python 3.11 or 3.12** | Every library here supports it |
| 3 | Environment | venv, conda, uv, poetry | **venv** | Built in, nothing extra to install |
| 4 | Notebooks | VS Code notebooks, Jupyter Lab, Colab, Databricks | **VS Code notebooks** | Same window as the code |
| 5 | Version control | Git + GitHub, GitLab, Bitbucket | **Git + GitHub** | Already set up; GitHub is what recruiters look at |
| 6 | Git workflow | VS Code UI, `git` CLI, `gh` CLI, GitHub Desktop | **Git CLI + `gh`** | Worked when the VS Code publish button did not |
| 7 | Doc loading | requests, wget, Scrapy | **requests** | Simple and enough |
| 8 | HTML parsing | BeautifulSoup, lxml, trafilatura | **BeautifulSoup** | Easy and well documented |
| 9 | PDF parsing | pypdf, pdfplumber, PyMuPDF, unstructured | **pypdf** (PyMuPDF if layouts get messy) | Free and light |
| 10 | Chunking | Own code, LangChain splitters, LlamaIndex | **Own code** | Needed to test 3 chunk sizes and learn what chunking does |
| 11 | Embeddings | sentence-transformers, Ollama embeddings, OpenAI, Gemini embeddings, Cohere | **sentence-transformers `all-MiniLM-L6-v2`** | Free, local, CPU only, no key |
| 12 | Vector store | ChromaDB, FAISS, Qdrant, pgvector, Databricks Vector Search | **ChromaDB** | Local, metadata filters, easy to swap later |
| 13 | Keyword / hybrid search | rank-bm25, Elasticsearch, Chroma only | **rank-bm25** | Adds hybrid search with almost no setup |
| 14 | LLM (answers) | Ollama (local), Groq, Gemini, OpenRouter, Hugging Face, Claude, OpenAI | **Ollama first, Gemini or Groq second** | Free; the provider sits behind one setting so you can compare them |
| 15 | App / UI | Streamlit, Gradio, Flask, FastAPI + React | **Streamlit** | Fastest way to a demo with citations |
| 16 | Evaluation | Own recall@k script, Ragas, TruLens | **Own recall@k script** | 15 questions is enough; shows you understand the metric |
| 17 | Data table format | Parquet, CSV, Delta Lake, SQLite | **Parquet** (Delta later on Databricks) | Small, typed, fast |
| 18 | Testing | pytest, unittest | **pytest** | Standard |
| 19 | Formatting / lint | ruff, black, flake8 | **ruff** | One fast tool for both |
| 20 | Secrets | Environment variables, `.env` + python-dotenv, secret manager | **`.env` + python-dotenv** (git-ignored) | Keys never go in the repo |
| 21 | Dependency list | requirements.txt, pyproject.toml | **requirements.txt** | Simple |
| 22 | Diagrams | Mermaid, draw.io, Excalidraw | **Mermaid in the README** | Renders on GitHub |
| 23 | CI (optional) | GitHub Actions | **GitHub Actions** | Free for public repos; run tests and ruff on each push |
| 24 | Cloud (later, optional) | Databricks Free Edition, Databricks trial, Azure | **Later** | Map the design to Databricks in the README once the local version works |

## Not needed for now

- Paid LLM APIs (Claude, OpenAI, paid Gemini)
- Databricks Vector Search and Model Serving
- Docker, until the app is finished
- LangChain or LlamaIndex, because writing the pipeline by hand is the learning goal

## Check before Week 1

- [ ] Python 3.11 or 3.12 installed (`python --version`)
- [ ] VS Code with the Python and Jupyter extensions
- [ ] Git and `gh` working (already done)
- [ ] Ollama installed, with one small model pulled
- [ ] Free Gemini key from Google AI Studio (optional, second provider)
