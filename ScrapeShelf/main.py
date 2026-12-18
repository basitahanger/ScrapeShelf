"""ScrapeShelf command-line interface.

Run from the project root:  python main.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import config
from src.exporter import export_to_csv, sanitize_filename
from src.scraper import BookScraper, ScrapeResult
from src.utils import get_logger, setup_logging

BANNER = """========================================
             SCRAPESHELF
       PYTHON WEB SCRAPING TOOL
========================================"""

MENU = """
Choose an option:

1. Scrape the complete catalogue
2. Scrape a selected number of pages
3. Exit
"""


def configure_console() -> None:
    """Make console output UTF-8 so titles with accents print on Windows."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def prompt_menu_choice() -> str:
    """Ask until the user enters 1, 2 or 3."""
    while True:
        choice = input("Enter your choice (1-3): ").strip()
        if choice in {"1", "2", "3"}:
            return choice
        print("Invalid choice. Please enter 1, 2 or 3.")


def prompt_page_count() -> int:
    """Ask until the user enters a positive whole number."""
    while True:
        raw = input(
            f"How many pages? (1-{config.MAX_CATALOGUE_PAGES}; the site has fewer, "
            "scraping stops at the last page): "
        ).strip()
        if raw.isdigit() and int(raw) >= 1:
            return min(int(raw), config.MAX_CATALOGUE_PAGES)
        print("Please enter a whole number of 1 or more.")


def prompt_filename() -> Optional[str]:
    """Optionally ask for a custom CSV filename. Enter = timestamped default."""
    while True:
        raw = input("CSV filename (press Enter for automatic timestamped name): ").strip()
        if not raw:
            return None
        try:
            return sanitize_filename(raw)
        except ValueError as error:
            print(f"  {error}")


def print_summary(result: ScrapeResult, csv_path: Optional[Path]) -> None:
    """Show the final scraping summary."""
    print("\n--- Scraping summary ---")
    print(f"Pages scraped      : {result.pages_scraped}")
    print(f"Books collected    : {len(result.books)}")
    print(f"Duplicates removed : {result.duplicates_removed}")
    print(f"Errors/warnings    : {len(result.errors)}")
    for message in result.errors:
        print(f"  - {message}")
    if csv_path is not None:
        print(f"CSV file           : {csv_path}")
    else:
        print("CSV file           : not created (no books were collected)")
    print(f"Log file           : {config.LOG_DIR / config.LOG_FILE_NAME}")


def run_scrape(max_pages: Optional[int]) -> None:
    """Run one scraping job and export the results."""
    logger = get_logger("main")
    filename = prompt_filename()
    print()
    scraper = BookScraper()
    try:
        result = scraper.scrape(max_pages=max_pages, progress=print)
    except Exception as error:  # last-resort guard so the menu keeps working
        logger.exception("Unexpected scraping failure")
        print(f"Unexpected error: {error}")
        return

    csv_path: Optional[Path] = None
    if result.books:
        try:
            csv_path = export_to_csv(result.books, config.DATA_DIR, filename)
        except OSError as error:
            logger.exception("Could not write CSV")
            print(f"Could not write the CSV file: {error}")
    print_summary(result, csv_path)


def main() -> None:
    """Show the menu until the user chooses to exit."""
    configure_console()
    setup_logging()
    print(BANNER)

    while True:
        print(MENU)
        choice = prompt_menu_choice()
        if choice == "3":
            print("Goodbye!")
            return
        pages = None if choice == "1" else prompt_page_count()
        run_scrape(pages)
        print()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted. Goodbye!")
