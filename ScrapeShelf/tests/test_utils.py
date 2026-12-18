"""Tests for src/utils.py."""

from src.utils import (
    clean_price,
    clean_text,
    is_valid_url,
    normalize_availability,
    remove_duplicates,
    setup_logging,
    get_logger,
)


def test_clean_text():
    assert clean_text("  a \n  b\t c ") == "a b c"
    assert clean_text(None) == ""


def test_clean_price():
    assert clean_price("£51.77") == "51.77"
    assert clean_price("Â£51.77") == "51.77"
    assert clean_price(" £5 ") == "5.00"
    assert clean_price("free") == ""
    assert clean_price(None) == ""


def test_normalize_availability():
    assert normalize_availability("\n  In stock  \n") == "In stock"
    assert normalize_availability("Out of stock") == "Out of stock"
    assert normalize_availability("  Pre-order  now ") == "Pre-order now"
    assert normalize_availability(None) == ""


def test_is_valid_url():
    assert is_valid_url("https://books.toscrape.com/x")
    assert not is_valid_url("catalogue/x")
    assert not is_valid_url("ftp://example.com/x")
    assert not is_valid_url("")
    assert not is_valid_url(None)


def test_remove_duplicates_keeps_first_and_order():
    records = [
        {"product_url": "a", "title": "first"},
        {"product_url": "b", "title": "b"},
        {"product_url": "a", "title": "second"},
    ]
    result = remove_duplicates(records)
    assert [r["title"] for r in result] == ["first", "b"]


def test_logging_writes_file_and_is_idempotent(tmp_path):
    setup_logging(tmp_path)
    log_file = setup_logging(tmp_path)
    get_logger("test").info("hello log")
    for handler in __import__("logging").getLogger("scrapeshelf").handlers:
        handler.flush()
    assert log_file.exists()
    assert log_file.read_text(encoding="utf-8").count("hello log") == 1
