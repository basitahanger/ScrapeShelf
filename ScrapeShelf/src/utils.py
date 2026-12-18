"""Reusable helpers: text cleaning, validation, de-duplication, logging."""

from __future__ import annotations

import logging
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable, Optional
from urllib.parse import urlparse

import config

LOGGER_NAME = "scrapeshelf"
_PRICE_PATTERN = re.compile(r"\d[\d,]*(?:\.\d+)?")


def setup_logging(log_dir: Optional[Path] = None, level: Optional[str] = None) -> Path:
    """Configure file logging and return the log file path.

    Safe to call more than once: previous ScrapeShelf handlers are replaced
    instead of duplicated.
    """
    log_directory = Path(log_dir) if log_dir else config.LOG_DIR
    log_directory.mkdir(parents=True, exist_ok=True)
    log_file = log_directory / config.LOG_FILE_NAME

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(getattr(logging, (level or config.LOG_LEVEL).upper(), logging.INFO))
    logger.propagate = False

    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(config.LOG_FORMAT))
    logger.addHandler(file_handler)
    return log_file


def get_logger(name: str) -> logging.Logger:
    """Return a child logger of the ScrapeShelf logger."""
    return logging.getLogger(f"{LOGGER_NAME}.{name}")


def clean_text(value: Optional[str]) -> str:
    """Collapse runs of whitespace and strip the ends. ``None`` becomes ``""``."""
    if not value:
        return ""
    return " ".join(value.split())


def clean_price(raw_price: Optional[str]) -> str:
    """Return the numeric part of a price with two decimals, e.g. ``"51.77"``.

    Handles currency symbols and the "Â£" garbage produced when a page is
    decoded with the wrong encoding. Returns ``""`` if no number is found.
    """
    match = _PRICE_PATTERN.search(clean_text(raw_price))
    if not match:
        return ""
    try:
        return f"{Decimal(match.group().replace(',', '')):.2f}"
    except InvalidOperation:
        return ""


def normalize_availability(raw_text: Optional[str]) -> str:
    """Normalise availability text, e.g. ``"\\n In stock \\n"`` -> ``"In stock"``."""
    text = clean_text(raw_text)
    lowered = text.lower()
    if "out of stock" in lowered:
        return "Out of stock"
    if "in stock" in lowered:
        return "In stock"
    return text


def is_valid_url(url: Optional[str]) -> bool:
    """Return True if ``url`` is an absolute http(s) URL."""
    if not url:
        return False
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def remove_duplicates(records: Iterable[dict], key: str = "product_url") -> list[dict]:
    """Drop records whose ``key`` was already seen, keeping the first one."""
    seen: set = set()
    unique: list[dict] = []
    for record in records:
        identifier = record.get(key)
        if identifier in seen:
            continue
        seen.add(identifier)
        unique.append(record)
    return unique
