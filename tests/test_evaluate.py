import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from evaluate import is_relevant, recall_at

ITEM = {"page": "kafka.apache.org/intro", "answers": ["Topics are partitioned"]}


def test_relevant_needs_the_right_page_and_passage():
    url = "https://kafka.apache.org/intro/"
    assert is_relevant(url, "So topics are\npartitioned, meaning...", ITEM)
    assert not is_relevant(url, "Topics hold events.", ITEM)
    assert not is_relevant("https://example.org", "Topics are partitioned", ITEM)


def test_recall_counts_hits_within_k():
    ranks = [1, 4, None, 2]
    assert recall_at(ranks, 1) == 0.25
    assert recall_at(ranks, 3) == 0.5
    assert recall_at(ranks, 5) == 0.75
