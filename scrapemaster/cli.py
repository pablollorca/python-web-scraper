"""
Command-line interface for ScrapeMaster.

Run ``python -m scrapemaster`` or ``scrapemaster`` (after installation)
to use the CLI.

Usage examples::

    # Scrape a page and print extracted links as JSON
    scrapemaster https://example.com --extract links --format json

    # Scrape a page and save all text to a CSV file
    scrapemaster https://example.com --extract text -o output.csv

    # Extract tables and export to Excel
    scrapemaster https://example.com --extract tables -o tables.xlsx
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from typing import Any, Dict, List, Optional, Sequence

from scrapemaster import __version__
from scrapemaster.scraper import ScrapeMaster
from scrapemaster.exporters import get_exporter


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """Create and return the argument parser."""

    parser = argparse.ArgumentParser(
        prog="scrapemaster",
        description=(
            "ScrapeMaster -- a versatile web scraping toolkit.\n\n"
            "Fetch a web page and extract links, tables, or text.\n"
            "Results can be printed to stdout or saved as CSV, JSON, or Excel."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  scrapemaster https://example.com --extract links\n"
            "  scrapemaster https://example.com --extract tables -o data.csv\n"
            "  scrapemaster https://example.com --extract text -f json -o out.json\n"
        ),
    )

    parser.add_argument(
        "url",
        help="URL of the page to scrape.",
    )

    parser.add_argument(
        "-e",
        "--extract",
        choices=["links", "tables", "text"],
        default="links",
        help="Type of data to extract (default: links).",
    )

    parser.add_argument(
        "-f",
        "--format",
        choices=["json", "csv", "xlsx"],
        default="json",
        help="Output format (default: json).",
    )

    parser.add_argument(
        "-o",
        "--output",
        metavar="FILE",
        default=None,
        help="Write results to FILE instead of stdout.",
    )

    parser.add_argument(
        "--selector",
        default=None,
        help="CSS selector to narrow the extraction scope (text mode only).",
    )

    parser.add_argument(
        "--rate-limit",
        type=float,
        default=1.0,
        metavar="SECS",
        help="Minimum seconds between requests (default: 1.0).",
    )

    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        metavar="N",
        help="Max retry attempts per request (default: 3).",
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        metavar="SECS",
        help="Request timeout in seconds (default: 30).",
    )

    parser.add_argument(
        "--user-agent",
        default=None,
        metavar="UA",
        help="Custom User-Agent header string.",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose (DEBUG) logging.",
    )

    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Suppress all log output.",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    return parser


# ---------------------------------------------------------------------------
# Extraction dispatcher
# ---------------------------------------------------------------------------


def run_extraction(
    scraper: ScrapeMaster,
    url: str,
    mode: str,
    selector: Optional[str] = None,
) -> Any:
    """Scrape *url* and return the extracted data.

    Returns
    -------
    list or str
        Structured data (links/tables) or plain text.
    """
    soup = scraper.scrape_page(url)

    if mode == "links":
        return scraper.extract_links(soup, base_url=url)

    if mode == "tables":
        tables = scraper.extract_tables(soup)
        # Flatten into records for easy export
        records: List[Dict[str, Any]] = []
        for table_idx, table in enumerate(tables):
            if not table:
                continue
            headers = table[0]
            for row in table[1:]:
                record = dict(zip(headers, row))
                record["_table"] = table_idx
                records.append(record)
        return records if records else tables

    if mode == "text":
        text = scraper.extract_text(soup, selector=selector)
        return [{"text": line} for line in text.splitlines() if line.strip()]

    return []


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entry point. Returns an exit code (0 = success)."""

    parser = build_parser()
    args = parser.parse_args(argv)

    # Logging ----------------------------------------------------------
    if args.quiet:
        log_level = logging.CRITICAL
    elif args.verbose:
        log_level = logging.DEBUG
    else:
        log_level = logging.INFO

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    # Build scraper ----------------------------------------------------
    headers: Dict[str, str] = {}
    if args.user_agent:
        headers["User-Agent"] = args.user_agent

    scraper = ScrapeMaster(
        headers=headers or None,
        rate_limit=args.rate_limit,
        max_retries=args.retries,
        timeout=args.timeout,
    )

    # Scrape -----------------------------------------------------------
    try:
        with scraper:
            data = run_extraction(
                scraper, args.url, args.extract, selector=args.selector
            )
    except Exception as exc:
        logging.error("Scraping failed: %s", exc)
        return 1

    # Output -----------------------------------------------------------
    if args.output:
        exporter = get_exporter(args.format, args.output)
        path = exporter.export(data)
        logging.info("Results saved to %s", path)
    else:
        # Print to stdout
        if isinstance(data, str):
            print(data)
        else:
            print(json.dumps(data, indent=2, ensure_ascii=False))

    return 0


if __name__ == "__main__":
    sys.exit(main())
