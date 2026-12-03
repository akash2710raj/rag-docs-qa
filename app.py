"""Search the documents in the browser.

Usage:
    streamlit run app.py
"""

import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from chunk import SETTINGS

from generate import LLMError, generate, is_no_answer
from index import CHROMA_DIR, CHUNKS_FILE, collection_name, get_client, load_model
from retrieve import search

st.set_page_config(page_title="rag-docs-qa", page_icon="🔎", layout="wide")


@st.cache_resource(show_spinner="Loading the embedding model...")
def model_and_client():
    return load_model(), get_client()


@st.cache_data
def load_chunks(modified: float) -> pd.DataFrame:
    """`modified` makes the cache refresh when the chunk file changes."""
    return pd.read_parquet(CHUNKS_FILE)


@st.cache_data(show_spinner="Writing the answer...")
def cached_answer(question: str, chunks: list[dict]) -> str:
    """Reuse the answer for the same question and chunks, to save free-tier requests."""
    return generate(question, chunks)


st.title("rag-docs-qa: ask about Spark, Kafka and Databricks")
st.caption("Answers are written by an LLM from the matching text below. Check the sources.")

if not CHUNKS_FILE.exists() or not CHROMA_DIR.exists():
    st.error("No data yet. Run ingest.py, parse.py, chunk.py and index.py from the src folder.")
    st.stop()

chunks = load_chunks(CHUNKS_FILE.stat().st_mtime)
model, client = model_and_client()  # load when the page opens, not on the first question

with st.sidebar:
    st.header("Search settings")
    mode = st.radio("Method", ["hybrid", "vector", "keyword"])
    source = st.selectbox("Source", ["all", *sorted(chunks["source"].unique())])
    size, overlap = st.selectbox(
        "Chunk size / overlap (words)",
        SETTINGS,
        index=SETTINGS.index((200, 40)),
        format_func=lambda s: f"{s[0]} / {s[1]}",
    )
    k = st.slider("Number of results", 1, 10, 5)
    use_llm = st.toggle("Write an answer with the LLM", value=True)



def clear_question() -> None:
    """Runs before the page redraws, which is when the text box can still be changed."""
    st.session_state["question"] = ""


question = st.text_input("Your question", placeholder="How does Kafka split data?", key="question")
st.button("Clear", on_click=clear_question)

if question.strip():
    started = time.perf_counter()
    rows = chunks[(chunks["chunk_size"] == size) & (chunks["overlap"] == overlap)]
    collection = client.get_collection(collection_name(size, overlap), embedding_function=None)
    results = search(
        question, rows, collection, model, k, mode, None if source == "all" else source
    )
    st.caption(f"Search took {time.perf_counter() - started:.1f} s")
    if results.empty:
        st.warning("No matching chunks. Try other words, or the vector or hybrid method.")
    elif use_llm:
        st.header("Answer")
        answer = ""
        try:
            started = time.perf_counter()
            answer = cached_answer(question, results.to_dict("records"))
            st.markdown(answer)
            st.caption(f"The LLM took {time.perf_counter() - started:.1f} s")
        except LLMError as error:
            st.error(str(error))
        if is_no_answer(answer):
            st.stop()  # none of the chunks answered, so don't present them as sources
        st.header("Sources")
    for number, row in enumerate(results.itertuples(), start=1):
        with st.container(border=True):
            st.subheader(f"{number}. {row.title} › {row.heading}")
            st.markdown(f"`{row.source}` · [open the source page]({row.url})")
            st.text(row.text if len(row.text) <= 500 else row.text[:500] + " ...")
            if len(row.text) > 500:
                with st.expander("Show the whole chunk"):
                    st.text(row.text)
