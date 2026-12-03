import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ingest import PAGES, visible_text


def test_visible_text_drops_scripts_and_styles():
    html = "<html><style>p{}</style><script>var x=1</script><p>Hello   Kafka</p></html>"
    assert visible_text(html) == "Hello Kafka"


def test_pages_use_https():
    assert all(url.startswith("https://") for _, url in PAGES.values())
