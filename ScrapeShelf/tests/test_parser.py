"""Tests for src/parser.py using local HTML fixtures (no network)."""

import pytest
from bs4 import BeautifulSoup

from src.parser import (
    build_product_url,
    get_next_page_url,
    parse_book,
    parse_catalogue_page,
    parse_rating,
)

BASE = "https://books.toscrape.com/"


def make_article(
    title="A Light in the Attic",
    href="catalogue/a-light-in-the-attic_1000/index.html",
    rating_class="star-rating Three",
    price="£51.77",
    availability="\n    \n        In stock\n    \n",
):
    parts = ['<article class="product_pod">']
    if href is not None:
        parts.append(f'<h3><a href="{href}" title="{title}">{title[:10]}...</a></h3>')
    if rating_class is not None:
        parts.append(f'<p class="{rating_class}"><i class="icon-star"></i></p>')
    parts.append('<div class="product_price">')
    if price is not None:
        parts.append(f'<p class="price_color">{price}</p>')
    if availability is not None:
        parts.append(f'<p class="instock availability">{availability}</p>')
    parts.append("</div></article>")
    return "".join(parts)


def page(*articles, next_href=None):
    nxt = f'<ul class="pager"><li class="next"><a href="{next_href}">next</a></li></ul>' if next_href else ""
    return f"<html><body><ol>{''.join(articles)}</ol>{nxt}</body></html>"


def first_article(html):
    return BeautifulSoup(html, "html.parser").select_one("article")


def test_parse_book_extracts_all_fields():
    article = first_article(make_article())
    book = parse_book(article, BASE, 1)
    assert book == {
        "title": "A Light in the Attic",
        "price": "51.77",
        "rating": 3,
        "availability": "In stock",
        "product_url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        "catalogue_page": 1,
    }


@pytest.mark.parametrize(
    "word,expected",
    [("One", 1), ("Two", 2), ("Three", 3), ("Four", 4), ("Five", 5)],
)
def test_rating_conversion(word, expected):
    tag = BeautifulSoup(f'<p class="star-rating {word}"></p>', "html.parser").p
    assert parse_rating(tag) == expected


def test_rating_missing_or_unknown_returns_none():
    assert parse_rating(None) is None
    tag = BeautifulSoup('<p class="star-rating Seven"></p>', "html.parser").p
    assert parse_rating(tag) is None
    tag = BeautifulSoup('<p class="star-rating"></p>', "html.parser").p
    assert parse_rating(tag) is None


def test_missing_rating_price_availability_do_not_crash():
    article = first_article(make_article(rating_class=None, price=None, availability=None))
    book = parse_book(article, BASE, 2)
    assert book["rating"] is None
    assert book["price"] == ""
    assert book["availability"] == ""
    assert book["title"] == "A Light in the Attic"
    assert book["catalogue_page"] == 2


def test_missing_link_skips_book():
    article = first_article(make_article(href=None))
    assert parse_book(article, BASE, 1) is None


def test_malformed_price_becomes_empty():
    article = first_article(make_article(price="N/A"))
    assert parse_book(article, BASE, 1)["price"] == ""


def test_price_with_encoding_garbage_is_cleaned():
    article = first_article(make_article(price="Â£1,051.7"))
    assert parse_book(article, BASE, 1)["price"] == "1051.70"


def test_title_falls_back_to_link_text_and_whitespace_cleaned():
    html = (
        '<article class="product_pod"><h3><a href="x_1/index.html">'
        "  Spaced   Title \n </a></h3></article>"
    )
    book = parse_book(first_article(html), BASE + "catalogue/page-2.html", 2)
    assert book["title"] == "Spaced Title"


def test_product_url_first_page_relative():
    assert (
        build_product_url("catalogue/book_1/index.html", BASE)
        == "https://books.toscrape.com/catalogue/book_1/index.html"
    )


def test_product_url_later_page_relative():
    assert (
        build_product_url("book_2/index.html", BASE + "catalogue/page-2.html")
        == "https://books.toscrape.com/catalogue/book_2/index.html"
    )


def test_product_url_empty_or_missing():
    assert build_product_url(None, BASE) == ""
    assert build_product_url("   ", BASE) == ""


def test_parse_catalogue_page_multiple_books_and_duplicates():
    html = page(
        make_article(title="Book A", href="catalogue/a_1/index.html"),
        make_article(title="Book B", href="catalogue/b_2/index.html", rating_class="star-rating Five"),
        make_article(title="Book A again", href="catalogue/a_1/index.html"),
        make_article(title="Broken", href=None),
    )
    books = parse_catalogue_page(html, BASE, 1)
    assert [b["title"] for b in books] == ["Book A", "Book B"]
    assert books[1]["rating"] == 5


def test_parse_catalogue_page_empty_html():
    assert parse_catalogue_page("<html></html>", BASE, 1) == []


def test_next_page_url_resolution():
    html = page(make_article(), next_href="catalogue/page-2.html")
    assert get_next_page_url(html, BASE) == "https://books.toscrape.com/catalogue/page-2.html"
    html2 = page(make_article(), next_href="page-3.html")
    assert (
        get_next_page_url(html2, BASE + "catalogue/page-2.html")
        == "https://books.toscrape.com/catalogue/page-3.html"
    )


def test_no_next_page_returns_none():
    assert get_next_page_url(page(make_article()), BASE) is None
