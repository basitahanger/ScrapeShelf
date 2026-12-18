"""Scraping workflow: fetch pages, follow pagination, collect records."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Optional

import requests

import config
from src.parser import get_next_page_url, parse_catalogue_page
from src.utils import get_logger, remove_duplicates

logger = get_logger("scraper")

ProgressCallback = Callable[[str], None]


class ScrapeError(Exception):
    """Raised when a page cannot be retrieved."""


class PageNotFoundError(ScrapeError):
    """Raised on HTTP 404 (retrying would not help)."""


@dataclass
class ScrapeResult:
    """Everything produced by one scraping run."""

    books: list[dict] = field(default_factory=list)
    pages_scraped: int = 0
    duplicates_removed: int = 0
    errors: list[str] = field(default_factory=list)


class BookScraper:
    """Scrapes the book catalogue page by page."""

    def __init__(
        self,
        base_url: str = config.BASE_URL,
        session: Optional[requests.Session] = None,
        timeout: float = config.REQUEST_TIMEOUT_SECONDS,
        max_retries: int = config.MAX_RETRIES,
        backoff_seconds: float = config.RETRY_BACKOFF_SECONDS,
        delay_seconds: float = config.REQUEST_DELAY_SECONDS,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.base_url = base_url
        self.session = session or requests.Session()
        self.timeout = timeout
        self.max_retries = max(1, max_retries)
        self.backoff_seconds = backoff_seconds
        self.delay_seconds = delay_seconds
        self._sleep = sleep

    def fetch_page(self, url: str) -> str:
        """Download ``url`` and return its HTML, retrying on temporary failures."""
        last_error: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.session.get(
                    url, headers=config.REQUEST_HEADERS, timeout=self.timeout
                )
                if response.status_code == 404:
                    raise PageNotFoundError(f"Page not found (404): {url}")
                response.raise_for_status()
                # The site does not declare a charset; force UTF-8 so "£" is correct.
                response.encoding = "utf-8"
                return response.text
            except PageNotFoundError:
                logger.error("404 for %s", url)
                raise
            except requests.RequestException as error:
                last_error = error
                logger.warning(
                    "Attempt %s/%s failed for %s: %s",
                    attempt, self.max_retries, url, error,
                )
                if attempt < self.max_retries:
                    self._sleep(self.backoff_seconds * attempt)
        raise ScrapeError(
            f"Could not fetch {url} after {self.max_retries} attempts: {last_error}"
        )

    def scrape(
        self,
        max_pages: Optional[int] = None,
        progress: Optional[ProgressCallback] = None,
    ) -> ScrapeResult:
        """Scrape up to ``max_pages`` pages (all pages when ``None``).

        Pagination follows each page's "next" link and stops when there is no
        next link, a page cannot be fetched, a URL repeats, or the limit is hit.
        """
        if max_pages is not None and max_pages < 1:
            raise ValueError("max_pages must be at least 1")
        page_limit = min(max_pages or config.MAX_CATALOGUE_PAGES, config.MAX_CATALOGUE_PAGES)

        def report(message: str) -> None:
            logger.info(message)
            if progress:
                progress(message)

        result = ScrapeResult()
        collected: list[dict] = []
        visited: set[str] = set()
        url: Optional[str] = self.base_url
        page_number = 1

        while url and page_number <= page_limit:
            if url in visited:
                report(f"Already visited {url}; stopping to avoid a loop.")
                break
            visited.add(url)

            if page_number > 1 and self.delay_seconds > 0:
                self._sleep(self.delay_seconds)

            report(f"Scraping page {page_number}: {url}")
            try:
                html = self.fetch_page(url)
            except ScrapeError as error:
                message = f"Page {page_number}: {error}"
                result.errors.append(message)
                report(f"ERROR - {message}")
                break

            try:
                books = parse_catalogue_page(html, url, page_number)
                next_url = get_next_page_url(html, url)
            except Exception as error:  # parsing must never crash the whole run
                message = f"Page {page_number}: parsing failed: {error}"
                logger.exception(message)
                result.errors.append(message)
                report(f"ERROR - {message}")
                break

            if not books:
                warning = f"Page {page_number}: no books found"
                result.errors.append(warning)
                report(f"WARNING - {warning}")

            collected.extend(books)
            result.pages_scraped += 1
            report(
                f"  Found {len(books)} books on page {page_number} "
                f"(total so far: {len(collected)})"
            )

            url = next_url
            page_number += 1

        if url is None:
            report("No further catalogue pages found.")

        unique = remove_duplicates(collected)
        result.duplicates_removed = len(collected) - len(unique)
        result.books = unique
        return result
