import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from retrieve import fuse, keyword_search, tokenize

ROWS = pd.DataFrame(
    {
        "chunk_id": ["a", "b", "c"],
        "title": ["Kafka", "Spark", "Spark"],
        "heading": ["Topics", "Tuning", "Intro"],
        "text": [
            "Topics are split into partitions.",
            "Set spark.executor.memory to control memory.",
            "Spark runs jobs on a cluster.",
        ],
    }
)


def test_tokenize_keeps_config_names_whole():
    assert tokenize("Set spark.executor.memory.") == ["set", "spark.executor.memory"]


def test_keyword_search_finds_the_exact_name():
    assert keyword_search("spark.executor.memory", ROWS, k=3) == ["b"]


def test_keyword_search_returns_nothing_without_shared_words():
    assert keyword_search("giraffe", ROWS, k=3) == []


def test_fuse_prefers_chunks_ranked_by_both_methods():
    assert fuse([["a", "b"], ["c", "b"]], k=1) == ["b"]
