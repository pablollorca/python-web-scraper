#!/usr/bin/env python3
"""
Example: Scrape the book catalogue from books.toscrape.com.

Demonstrates how to extract product data (title, price, rating,
availability) from a paginated catalogue and export it.

Usage::

    python examples/scrape_books.py
    python examples/scrape_books.py --pages 2 --format xlsx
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


BASE_URL = "https://books.toscrape.com"

RATING_MAP = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}


def _parse_rating(article) -> int:
    """Extract the star rating (1-5) from a book article element."""
    star_tag = article.select_one("p.star-rating")
    if star_tag:
        for cls in star_tag.get("class", []):
            if cls in RATING_MAP:
                return RATING_MAP[cls]
    return 0


def scrape_books(scraper: ScrapeMaster, max_pages: int = 3) -> List[Dict[str, str]]:
    """Scrape book data from books.toscrape.com.

    Parameters
    ----------
    scraper : ScrapeMaster
        Configured scraper instance.
    max_pages : int
        Maximum number of catalogue pages to scrape.

    Returns
    -------
    list of dict
        Each dict contains ``title``, ``price``, ``rating``,
        ``availability``, and ``url`` keys.
    """
    books: List[Dict[str, str]] = []
    url = f"{BASE_URL}/catalogue/page-1.html"

    for page_num in range(1, max_pages + 1):
        print(f"Scraping page {page_num} ... ({url})")
        soup = scraper.scrape_page(url)

        for article in soup.select("article.product_pod"):
            title_tag = article.select_one("h3 > a")
            price_tag = article.select_one("p.price_color")
            stock_tag = article.select_one("p.instock.availability")

            title = title_tag["title"] if title_tag else "N/A"
            link = (
                f"{BASE_URL}/catalogue/{title_tag['href']}"
                if title_tag and title_tag.get("href")
                else ""
            )
            price = price_tag.get_text(strip=True) if price_tag else "N/A"
            availability = (
                stock_tag.get_text(strip=True) if stock_tag else "Unknown"
            )
            rating = _parse_rating(article)

            books.append({
                "title": title,
                "price": price,
                "rating": str(rating),
                "availability": availability,
                "url": link,
            })

        # Follow the "next" link
        next_link = soup.select_one("li.next > a")
        if next_link and next_link.get("href"):
            href = next_link["href"]
            # Handle both relative and absolute hrefs
            if href.startswith("http"):
                url = href
            else:
                url = f"{BASE_URL}/catalogue/{href}"
        else:
            print("No more pages.")
            break

    return books


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scrape books.toscrape.com catalogue"
    )
    parser.add_argument(
        "--pages", type=int, default=2, help="Max pages to scrape (default: 2)"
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
        help="Output file path (default: output/books.<format>)",
    )
    args = parser.parse_args()

    output_dir = Path(__file__).resolve().parent.parent / "output"
    output_file = args.output or str(output_dir / f"books.{args.format}")

    with ScrapeMaster(rate_limit=0.5) as scraper:
        books = scrape_books(scraper, max_pages=args.pages)

    print(f"\nCollected {len(books)} books.")

    exporter = get_exporter(args.format, output_file)
    path = exporter.export(books)
    print(f"Results saved to {path}")


if __name__ == "__main__":
    main()
