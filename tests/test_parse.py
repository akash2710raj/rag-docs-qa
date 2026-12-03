import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from parse import parse_page

HTML = """
<html><head><title>Kafka intro - Docs</title></head><body>
<nav><p>Menu</p></nav>
<div id="content">
  <p>Opening text.</p>
  <h2>Topics</h2>
  <p>A topic has <b>partitions</b>.</p>
  <ul><li>Parent<ul><li>Child</li></ul></li></ul>
  <h2>References</h2>
  <p>Some citation.</p>
  <h3>Sub reference</h3>
  <p>Another citation.</p>
  <h2>Consumers</h2>
  <p>Consumers read events.</p>
</div></body></html>
"""


def sections():
    return parse_page(HTML, "spark")["sections"]


def test_sections_follow_headings():
    assert [s["heading"] for s in sections()] == ["Kafka intro", "Topics", "Consumers"]


def test_menu_and_reference_text_removed():
    text = " ".join(s["text"] for s in sections())
    assert "Menu" not in text
    assert "citation" not in text


def test_nested_list_text_appears_once():
    text = " ".join(s["text"] for s in sections())
    assert text.count("Child") == 1
