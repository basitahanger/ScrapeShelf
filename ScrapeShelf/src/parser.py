"""HTML parsing: turn catalogue page HTML into clean book records."""

from __future__ import annotations

from typing import Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from bs4.element import Tag

from src.utils import (
    clean_price,
    clean_text,
    get_logger,
    is_valid_url,
    normalize_availability,
    remove_duplicates,
)

logger = get_logger("parser")

RATING_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def parse_rating(rating_tag: Optional[Tag]) -> Optional[int]:
    """Convert ``<p class="star-rating Three">`` into ``3``.

    Returns ``None`` if the tag is missing or has no recognised rating word.
    """
    if rating_tag is None:
        return None
    for css_class in rating_tag.get("class", []):
        rating = RATING_WORDS.get(css_class.lower())
        if rating is not None:
            return rating
    return None


def build_product_url(href: Optional[str], page_url: str) -> str:
    """Build an absolute product URL from a (possibly relative) ``href``.

    The link is resolved against the page it was found on, because the first
    page uses ``catalogue/...`` while later pages use plain relative paths.
    Returns ``""`` when the result is not a valid URL.
    """
    if not href or not href.strip():
        return ""
    absolute = urljoin(page_url, href.strip())
    return absolute if is_valid_url(absolute) else ""


def parse_book(article: Tag, page_url: str, page_number: int) -> Optional[dict]:
    """Extract one book record from an ``<article class="product_pod">``.

    Returns ``None`` when the title or product URL is missing, since a record
    without them cannot be identified. Other missing fields become empty.
    """
    link_tag = article.select_one("h3 a")
    title = ""
    product_url = ""
    if link_tag is not None:
        title = clean_text(link_tag.get("title") or link_tag.get_text())
        product_url = build_product_url(link_tag.get("href"), page_url)

    if not title or not product_url:
        logger.warning("Skipping a book on page %s: missing title or URL", page_number)
        return None

    price_tag = article.select_one("p.price_color")
    availability_tag = article.select_one("p.availability")
    rating_tag = article.select_one("p.star-rating")

    rating = parse_rating(rating_tag)
    price = clean_price(price_tag.get_text() if price_tag else "")
    availability = normalize_availability(
        availability_tag.get_text() if availability_tag else ""
    )

    if rating is None:
        logger.warning("No rating found for '%s' (page %s)", title, page_number)
    if not price:
        logger.warning("No price found for '%s' (page %s)", title, page_number)

    return {
        "title": title,
        "price": price,
        "rating": rating,
        "availability": availability,
        "product_url": product_url,
        "catalogue_page": page_number,
    }


def parse_catalogue_page(html: str, page_url: str, page_number: int) -> list[dict]:
    """Parse every book on a catalogue page. Duplicates on the page are removed."""
    soup = BeautifulSoup(html, "html.parser")
    books = []
    for article in soup.select("article.product_pod"):
        book = parse_book(article, page_url, page_number)
        if book is not None:
            books.append(book)
    return remove_duplicates(books)


def get_next_page_url(html: str, current_url: str) -> Optional[str]:
    """Return the absolute URL of the next catalogue page, or ``None`` if last."""
    soup = BeautifulSoup(html, "html.parser")
    next_link = soup.select_one("li.next > a[href]")
    if next_link is None:
        return None
    next_url = urljoin(current_url, next_link["href"].strip())
    return next_url if is_valid_url(next_url) else None
