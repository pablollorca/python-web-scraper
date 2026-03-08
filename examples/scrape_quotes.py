#!/usr/bin/env python3
"""
Example: Scrape quotes from quotes.toscrape.com.

Demonstrates how to use ScrapeMaster to extract structured data from
a paginated website and export the results to multiple formats.

Usage::

    python examples/scrape_quotes.py
    python examples/scrape_quotes.py --pages 3 --format csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List

# Allow running from the project root without installing the package
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scrapemaster.scraper import ScrapeMaster
from scrapemaster.exporters import get_exporter


BASE_URL = "https://quotes.toscrape.com"


def scrape_quotes(scraper: ScrapeMaster, max_pages: int = 5) -> List[Dict[str, str]]:
    """Scrape quotes, authors, and tags from quotes.toscrape.com.

    Parameters
    ----------
    scraper : ScrapeMaster
        Configured scraper instance.
    max_pages : int
        Maximum number of pages to scrape.

    Returns
    -------
    list of dict
        Each dict contains ``quote``, ``author``, and ``tags`` keys.
    """
    quotes: List[Dict[str, str]] = []
    url = BASE_URL

    for page_num in range(1, max_pages + 1):
        print(f"Scraping page {page_num} ... ({url})")
        soup = scraper.scrape_page(url)

        for block in soup.select("div.quote"):
            text_el = block.select_one("span.text")
            author_el = block.select_one("small.author")
            tag_els = block.select("a.tag")

            quote_text = text_el.get_text(strip=True) if text_el else ""
            author = author_el.get_text(strip=True) if author_el else ""
            tags = ", ".join(t.get_text(strip=True) for t in tag_els)

            quotes.append({
                "quote": quote_text,
                "author": author,
                "tags": tags,
                "page": str(page_num),
            })

        # Follow the "Next" link if it exists
        next_btn = soup.select_one("li.next > a")
        if next_btn and next_btn.get("href"):
            url = BASE_URL + next_btn["href"]
        else:
            print("No more pages.")
            break

    return quotes


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape quotes.toscrape.com")
    parser.add_argument(
        "--pages", type=int, default=3, help="Max pages to scrape (default: 3)"
    )
    parser.add_argument(
        "--format",
        choices=["csv", "json", "xlsx"],
        default="json",
        help="Output format (default: json)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output file path (default: output/quotes.<format>)",
    )
    args = parser.parse_args()

    output_dir = Path(__file__).resolve().parent.parent / "output"
    output_file = args.output or str(output_dir / f"quotes.{args.format}")

    with ScrapeMaster(rate_limit=0.5) as scraper:
        quotes = scrape_quotes(scraper, max_pages=args.pages)

    print(f"\nCollected {len(quotes)} quotes.")

    exporter = get_exporter(args.format, output_file)
    path = exporter.export(quotes)
    print(f"Results saved to {path}")


if __name__ == "__main__":
    main()
