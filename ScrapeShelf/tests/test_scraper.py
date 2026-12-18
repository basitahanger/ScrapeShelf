"""Tests for src/scraper.py with a fake HTTP session (no network)."""

import pytest
import requests

from src.scraper import BookScraper, ScrapeError

BASE = "https://books.toscrape.com/"
P2 = "https://books.toscrape.com/catalogue/page-2.html"
P3 = "https://books.toscrape.com/catalogue/page-3.html"


def article(title, href):
    return (
        f'<article class="product_pod"><h3><a href="{href}" title="{title}">{title}</a></h3>'
        '<p class="star-rating Two"></p><p class="price_color">£10.00</p>'
        '<p class="instock availability">In stock</p></article>'
    )


def page(articles, next_href=None):
    nxt = f'<li class="next"><a href="{next_href}">next</a></li>' if next_href else ""
    return f"<html><body>{''.join(articles)}<ul>{nxt}</ul></body></html>"


class FakeResponse:
    def __init__(self, text="", status_code=200):
        self.text = text
        self.status_code = status_code
        self.encoding = None

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def get(self, url, headers=None, timeout=None):
        self.calls.append(url)
        item = self.responses[url]
        if isinstance(item, list):
            item = item.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def make_scraper(responses, sleeps=None, **kwargs):
    record = sleeps if sleeps is not None else []
    session = FakeSession(responses)
    scraper = BookScraper(
        session=session,
        sleep=record.append,
        delay_seconds=kwargs.pop("delay_seconds", 1.0),
        backoff_seconds=kwargs.pop("backoff_seconds", 2.0),
        **kwargs,
    )
    return scraper, session


def three_pages():
    return {
        BASE: FakeResponse(page([article("A", "catalogue/a_1/index.html"),
                                 article("B", "catalogue/b_2/index.html")], "catalogue/page-2.html")),
        P2: FakeResponse(page([article("C", "c_3/index.html")], "page-3.html")),
        P3: FakeResponse(page([article("D", "d_4/index.html")])),
    }


def test_scrapes_complete_catalogue_following_next_links():
    scraper, session = make_scraper(three_pages())
    result = scraper.scrape()
    assert result.pages_scraped == 3
    assert [b["title"] for b in result.books] == ["A", "B", "C", "D"]
    assert [b["catalogue_page"] for b in result.books] == [1, 1, 2, 3]
    assert result.books[2]["product_url"] == "https://books.toscrape.com/catalogue/c_3/index.html"
    assert session.calls == [BASE, P2, P3]
    assert result.errors == []


def test_selected_page_count_limits_scraping():
    scraper, session = make_scraper(three_pages())
    result = scraper.scrape(max_pages=2)
    assert result.pages_scraped == 2
    assert len(result.books) == 3
    assert session.calls == [BASE, P2]


def test_max_pages_larger_than_available_stops_at_last_page():
    scraper, _ = make_scraper(three_pages())
    assert scraper.scrape(max_pages=50).pages_scraped == 3


def test_invalid_max_pages_rejected():
    scraper, _ = make_scraper(three_pages())
    with pytest.raises(ValueError):
        scraper.scrape(max_pages=0)


def test_duplicates_across_pages_removed():
    responses = {
        BASE: FakeResponse(page([article("A", "catalogue/a_1/index.html")], "catalogue/page-2.html")),
        P2: FakeResponse(page([article("A", "a_1/index.html")])),
    }
    scraper, _ = make_scraper(responses)
    result = scraper.scrape()
    assert len(result.books) == 1
    assert result.duplicates_removed == 1


def test_polite_delay_between_pages_only():
    sleeps = []
    scraper, _ = make_scraper(three_pages(), sleeps=sleeps)
    scraper.scrape()
    assert sleeps == [1.0, 1.0]


def test_retry_succeeds_after_temporary_failure():
    sleeps = []
    responses = {BASE: [requests.ConnectionError("boom"), FakeResponse(page([article("A", "catalogue/a_1/index.html")]))]}
    scraper, session = make_scraper(responses, sleeps=sleeps)
    result = scraper.scrape()
    assert len(result.books) == 1
    assert session.calls == [BASE, BASE]
    assert sleeps == [2.0]  # backoff after first failure


def test_retries_exhausted_records_error_and_keeps_earlier_pages():
    responses = three_pages()
    responses[P2] = requests.Timeout("slow")
    scraper, session = make_scraper(responses, max_retries=3)
    result = scraper.scrape()
    assert result.pages_scraped == 1
    assert len(result.books) == 2
    assert len(result.errors) == 1 and "Page 2" in result.errors[0]
    assert session.calls.count(P2) == 3


def test_404_is_not_retried():
    scraper, session = make_scraper({BASE: FakeResponse(status_code=404)})
    result = scraper.scrape()
    assert session.calls == [BASE]
    assert result.books == [] and len(result.errors) == 1


def test_http_500_is_retried_then_reported():
    scraper, session = make_scraper({BASE: FakeResponse(status_code=500)}, max_retries=2)
    result = scraper.scrape()
    assert session.calls == [BASE, BASE]
    assert result.errors


def test_fetch_page_raises_scrape_error():
    scraper, _ = make_scraper({BASE: requests.ConnectionError("down")}, max_retries=2)
    with pytest.raises(ScrapeError):
        scraper.fetch_page(BASE)


def test_self_referencing_next_link_does_not_loop():
    responses = {BASE: FakeResponse(page([article("A", "catalogue/a_1/index.html")], BASE))}
    scraper, session = make_scraper(responses)
    result = scraper.scrape()
    assert result.pages_scraped == 1
    assert session.calls == [BASE]


def test_empty_page_warns_but_does_not_crash():
    scraper, _ = make_scraper({BASE: FakeResponse("<html></html>")})
    result = scraper.scrape()
    assert result.books == []
    assert any("no books" in e for e in result.errors)


def test_progress_messages_reported():
    messages = []
    scraper, _ = make_scraper(three_pages())
    scraper.scrape(progress=messages.append)
    assert any("Scraping page 1" in m for m in messages)
    assert any("Found 2 books on page 1" in m for m in messages)
    assert any("No further catalogue pages" in m for m in messages)
