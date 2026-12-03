"""Download public documentation pages into data/raw/ and record where each came from.

Usage:
    python src/ingest.py           # download pages that are missing
    python src/ingest.py --force   # download everything again
"""

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
MANIFEST = RAW_DIR / "manifest.json"

# name -> (source, url)
PAGES = {
    "spark_quick_start": ("spark", "https://spark.apache.org/docs/latest/quick-start.html"),
    "spark_rdd_guide": ("spark", "https://spark.apache.org/docs/latest/rdd-programming-guide.html"),
    "spark_sql_guide": (
        "spark",
        "https://spark.apache.org/docs/latest/sql-programming-guide.html",
    ),
    "spark_tuning": ("spark", "https://spark.apache.org/docs/latest/tuning.html"),
    "kafka_intro": ("kafka", "https://kafka.apache.org/intro"),
    "wiki_kafka": ("wikipedia", "https://en.wikipedia.org/wiki/Apache_Kafka"),
    "wiki_spark": ("wikipedia", "https://en.wikipedia.org/wiki/Apache_Spark"),
    "wiki_databricks": ("wikipedia", "https://en.wikipedia.org/wiki/Databricks"),
}

HEADERS = {"User-Agent": "rag-docs-qa-ingest/0.1 (learning project)"}


def visible_text(html: str) -> str:
    """Return the readable text of a page, used to spot empty or broken downloads."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return " ".join(soup.get_text(" ").split())


def fetch(url: str) -> requests.Response:
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return response


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="download again")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    failures = []

    for name, (source, url) in PAGES.items():
        path = RAW_DIR / f"{name}.html"
        if path.exists() and name in manifest and not args.force:
            print(f"skip  {name} (already downloaded)")
            continue
        try:
            response = fetch(url)
        except requests.RequestException as error:
            print(f"FAIL  {name}: {error}")
            failures.append(name)
            continue

        path.write_bytes(response.content)
        words = len(visible_text(path.read_text(encoding="utf-8", errors="replace")).split())
        manifest[name] = {
            "source": source,
            "url": response.url,
            "file": path.name,
            "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "words": words,
        }
        MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"ok    {name}: {words} words")
        time.sleep(1)  # be polite to the servers

    print(f"\n{len(PAGES) - len(failures)}/{len(PAGES)} pages available in {RAW_DIR}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
