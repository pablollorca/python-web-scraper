"""
Core scraping engine for ScrapeMaster.

Provides the main ``ScrapeMaster`` class which wraps *requests* and
*BeautifulSoup* behind a clean, batteries-included API with automatic
retries, rate-limiting, custom headers, and structured data extraction.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup, Tag

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Default configuration
# ---------------------------------------------------------------------------

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

DEFAULT_HEADERS: Dict[str, str] = {
    "User-Agent": DEFAULT_USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}


# ---------------------------------------------------------------------------
# Main class
# ---------------------------------------------------------------------------


class ScrapeMaster:
    """High-level web scraper with built-in retry logic and rate limiting.

    Parameters
    ----------
    headers : dict, optional
        HTTP headers sent with every request.  Merged on top of sensible
        defaults so you only need to override what matters.
    rate_limit : float, optional
        Minimum number of seconds to wait between consecutive requests.
        Defaults to ``1.0``.
    max_retries : int, optional
        How many times to retry a failed request before giving up.
        Defaults to ``3``.
    retry_delay : float, optional
        Base delay in seconds between retries (doubles on each attempt).
        Defaults to ``2.0``.
    timeout : int, optional
        Request timeout in seconds. Defaults to ``30``.
    parser : str, optional
        BeautifulSoup parser backend. Defaults to ``"lxml"``.

    Examples
    --------
    >>> scraper = ScrapeMaster(rate_limit=0.5)
    >>> page = scraper.scrape_page("https://example.com")
    >>> links = scraper.extract_links(page)
    """

    def __init__(
        self,
        headers: Optional[Dict[str, str]] = None,
        rate_limit: float = 1.0,
        max_retries: int = 3,
        retry_delay: float = 2.0,
        timeout: int = 30,
        parser: str = "lxml",
    ) -> None:
        self.headers: Dict[str, str] = {**DEFAULT_HEADERS, **(headers or {})}
        self.rate_limit = rate_limit
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.timeout = timeout
        self.parser = parser

        self._session = requests.Session()
        self._session.headers.update(self.headers)
        self._last_request_time: float = 0.0

        logger.info(
            "ScrapeMaster initialised (rate_limit=%.1fs, retries=%d)",
            self.rate_limit,
            self.max_retries,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _enforce_rate_limit(self) -> None:
        """Sleep if necessary to respect the configured rate limit."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.rate_limit:
            wait = self.rate_limit - elapsed
            logger.debug("Rate-limit: sleeping %.2fs", wait)
            time.sleep(wait)

    def _request_with_retries(self, url: str) -> requests.Response:
        """Send a GET request with exponential-backoff retries.

        Raises
        ------
        requests.HTTPError
            If the final attempt still fails.
        """
        delay = self.retry_delay
        last_exc: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            self._enforce_rate_limit()
            try:
                logger.debug("GET %s (attempt %d/%d)", url, attempt, self.max_retries)
                response = self._session.get(url, timeout=self.timeout)
                self._last_request_time = time.time()
                response.raise_for_status()
                return response
            except requests.RequestException as exc:
                last_exc = exc
                logger.warning(
                    "Request failed (attempt %d/%d): %s",
                    attempt,
                    self.max_retries,
                    exc,
                )
                if attempt < self.max_retries:
                    logger.info("Retrying in %.1fs ...", delay)
                    time.sleep(delay)
                    delay *= 2  # exponential back-off

        raise requests.HTTPError(
            f"All {self.max_retries} attempts failed for {url}"
        ) from last_exc

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def scrape_page(self, url: str) -> BeautifulSoup:
        """Fetch a URL and return a parsed BeautifulSoup document.

        Parameters
        ----------
        url : str
            The web page to fetch.

        Returns
        -------
        BeautifulSoup
            Parsed HTML document.
        """
        response = self._request_with_retries(url)
        soup = BeautifulSoup(response.text, self.parser)
        logger.info("Scraped %s (%d bytes)", url, len(response.content))
        return soup

    def extract_links(
        self,
        soup: BeautifulSoup,
        base_url: Optional[str] = None,
        *,
        absolute: bool = True,
    ) -> List[Dict[str, Optional[str]]]:
        """Extract all hyperlinks from a parsed page.

        Parameters
        ----------
        soup : BeautifulSoup
            Parsed HTML document.
        base_url : str, optional
            Base URL used to resolve relative links when *absolute* is True.
        absolute : bool, optional
            Convert relative URLs to absolute ones. Defaults to ``True``.

        Returns
        -------
        list of dict
            Each dict has ``"text"`` and ``"href"`` keys.
        """
        links: List[Dict[str, Optional[str]]] = []

        for anchor in soup.find_all("a", href=True):
            href: str = anchor["href"]
            text: str = anchor.get_text(strip=True)

            if absolute and base_url:
                href = urljoin(base_url, href)

            links.append({"text": text, "href": href})

        logger.info("Extracted %d links", len(links))
        return links

    def extract_tables(
        self,
        soup: BeautifulSoup,
        *,
        include_headers: bool = True,
    ) -> List[List[List[str]]]:
        """Extract all HTML tables as nested lists.

        Parameters
        ----------
        soup : BeautifulSoup
            Parsed HTML document.
        include_headers : bool, optional
            Prepend ``<th>`` cells as the first row. Defaults to ``True``.

        Returns
        -------
        list of list of list of str
            One outer list per ``<table>``, each containing rows of cell
            strings.
        """
        tables: List[List[List[str]]] = []

        for table in soup.find_all("table"):
            rows: List[List[str]] = []

            if include_headers:
                header_row = [
                    th.get_text(strip=True) for th in table.find_all("th")
                ]
                if header_row:
                    rows.append(header_row)

            for tr in table.find_all("tr"):
                cells = [td.get_text(strip=True) for td in tr.find_all("td")]
                if cells:
                    rows.append(cells)

            if rows:
                tables.append(rows)

        logger.info("Extracted %d table(s)", len(tables))
        return tables

    def extract_text(
        self,
        soup: BeautifulSoup,
        selector: Optional[str] = None,
        *,
        separator: str = "\n",
        strip: bool = True,
    ) -> str:
        """Extract visible text from the page or a CSS-selected subtree.

        Parameters
        ----------
        soup : BeautifulSoup
            Parsed HTML document.
        selector : str, optional
            CSS selector to narrow the extraction scope.  When ``None`` the
            entire ``<body>`` (or full document) is used.
        separator : str, optional
            String placed between text fragments. Defaults to ``"\\n"``.
        strip : bool, optional
            Strip leading/trailing whitespace from each fragment.
            Defaults to ``True``.

        Returns
        -------
        str
            Concatenated visible text.
        """
        target: Any = soup
        if selector:
            target = soup.select_one(selector)
            if target is None:
                logger.warning("Selector '%s' matched nothing", selector)
                return ""

        text: str = target.get_text(separator=separator, strip=strip)
        logger.info(
            "Extracted %d characters of text%s",
            len(text),
            f" (selector: {selector})" if selector else "",
        )
        return text

    def extract_elements(
        self,
        soup: BeautifulSoup,
        selector: str,
        *,
        attributes: Optional[List[str]] = None,
    ) -> List[Dict[str, Optional[str]]]:
        """Extract data from elements matching a CSS selector.

        Parameters
        ----------
        soup : BeautifulSoup
            Parsed HTML document.
        selector : str
            CSS selector string.
        attributes : list of str, optional
            HTML attributes to capture for each element.  The element's
            inner text is always included under the ``"text"`` key.

        Returns
        -------
        list of dict
            One dict per matched element.
        """
        results: List[Dict[str, Optional[str]]] = []
        attrs = attributes or []

        for element in soup.select(selector):
            record: Dict[str, Optional[str]] = {
                "text": element.get_text(strip=True)
            }
            for attr in attrs:
                record[attr] = element.get(attr)
            results.append(record)

        logger.info(
            "Selector '%s' matched %d element(s)", selector, len(results)
        )
        return results

    # ------------------------------------------------------------------
    # Context manager support
    # ------------------------------------------------------------------

    def close(self) -> None:
        """Close the underlying HTTP session."""
        self._session.close()
        logger.info("Session closed")

    def __enter__(self) -> "ScrapeMaster":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def __repr__(self) -> str:
        return (
            f"ScrapeMaster(rate_limit={self.rate_limit}, "
            f"max_retries={self.max_retries})"
        )
