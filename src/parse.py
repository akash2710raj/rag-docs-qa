"""Turn the downloaded HTML pages into clean text, grouped by section.

Usage:
    python src/parse.py

Reads data/raw/ and writes one .json (for the next step) and one .txt (for you to read)
per page into data/parsed/.
"""

import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "parsed"

# Where the real content lives on each kind of site. The first match wins.
CONTENT_SELECTORS = {
    "spark": ["div#content"],
    "kafka": ["div.td-content", "main"],
    "wikipedia": ["#mw-content-text .mw-parser-output"],
}

# Things inside the content area that are not worth searching.
NOISE_SELECTORS = [
    "script", "style", "noscript", "nav", "footer", "form", "button",
    "#markdown-toc", ".toc",
    "table.infobox", "table.navbox", "table.ambox", ".navbox", ".hatnote",
    "sup.reference", ".mw-editsection", ".reflist", ".mw-references-wrap",
]  # fmt: skip

# Sections that contain links and citations rather than explanations.
SKIP_HEADINGS = {"references", "external links", "see also", "further reading", "notes"}

HEADINGS = ["h1", "h2", "h3", "h4"]
BLOCKS = ["p", "li", "pre", "tr", "dt", "dd"]


def clean(text: str) -> str:
    """Collapse runs of whitespace into single spaces."""
    return re.sub(r"\s+", " ", text).strip()


def block_text(tag) -> str:
    if tag.name == "pre":  # keep line breaks in code
        return tag.get_text().strip()
    if tag.name == "tr":
        cells = [clean(cell.get_text()) for cell in tag.find_all(["th", "td"])]
        return " | ".join(cell for cell in cells if cell)
    return clean(tag.get_text())


def find_content(soup: BeautifulSoup, source: str):
    for selector in CONTENT_SELECTORS.get(source, []):
        found = soup.select_one(selector)
        if found:
            return found
    return soup.body or soup


def parse_page(html: str, source: str) -> dict:
    """Return {"title": ..., "sections": [{"heading": ..., "text": ...}, ...]}."""
    soup = BeautifulSoup(html, "html.parser")
    title = clean(soup.title.get_text()) if soup.title else ""
    title = re.split(r" [-|] ", title)[0]

    content = find_content(soup, source)
    for selector in NOISE_SELECTORS:
        for tag in content.select(selector):
            tag.extract()

    sections = []
    heading, lines = title, []
    skip_level = None  # set while we are inside an unwanted section

    def close_section():
        if lines:
            sections.append({"heading": heading, "text": "\n".join(lines)})

    for tag in content.find_all(HEADINGS + BLOCKS):
        if tag.find_parent(BLOCKS):  # already included in its parent block
            continue
        if tag.name in HEADINGS:
            level = int(tag.name[1])
            if skip_level is not None and level > skip_level:
                continue
            close_section()
            heading, lines = clean(tag.get_text()), []
            skip_level = level if heading.lower() in SKIP_HEADINGS else None
        elif skip_level is None:
            text = block_text(tag)
            if text:
                lines.append(text)
    close_section()
    return {"title": title, "sections": sections}


def word_count(page: dict) -> int:
    return sum(len(section["text"].split()) for section in page["sections"])


def main() -> int:
    manifest_path = RAW_DIR / "manifest.json"
    if not manifest_path.exists():
        print("No data found. Run: python src/ingest.py")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    empty = []

    for name, info in manifest.items():
        html = (RAW_DIR / info["file"]).read_text(encoding="utf-8", errors="replace")
        page = parse_page(html, info["source"])
        page.update(source=info["source"], url=info["url"], fetched_at=info["fetched_at"])

        (OUT_DIR / f"{name}.json").write_text(
            json.dumps(page, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        readable = "\n\n".join(f"## {s['heading']}\n{s['text']}" for s in page["sections"])
        (OUT_DIR / f"{name}.txt").write_text(readable, encoding="utf-8")

        words = word_count(page)
        print(f"{name:20} {len(page['sections']):3} sections  {words:6} words")
        if words == 0:
            empty.append(name)

    if empty:
        print("\nNo text found in:", ", ".join(empty))
        return 1
    print(f"\nParsed {len(manifest)} pages into {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
