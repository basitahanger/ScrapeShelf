"""Tests for src/exporter.py."""

import csv
from datetime import datetime

import pytest

import config
from src.exporter import build_timestamped_filename, export_to_csv, sanitize_filename

SAMPLE = [
    {
        "title": "Café Société",
        "price": "12.50",
        "rating": 4,
        "availability": "In stock",
        "product_url": "https://books.toscrape.com/catalogue/cafe_1/index.html",
        "catalogue_page": 1,
    },
    {
        "title": 'Title, with "quotes" and comma',
        "price": "9.99",
        "rating": 1,
        "availability": "In stock",
        "product_url": "https://books.toscrape.com/catalogue/q_2/index.html",
        "catalogue_page": 2,
    },
]


def read_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        return reader.fieldnames, list(reader)


def test_csv_has_required_headers(tmp_path):
    path = export_to_csv(SAMPLE, tmp_path)
    headers, _ = read_rows(path)
    assert headers == ["title", "price", "rating", "availability", "product_url", "catalogue_page"]


def test_exported_records_round_trip(tmp_path):
    path = export_to_csv(SAMPLE, tmp_path)
    _, rows = read_rows(path)
    assert len(rows) == 2
    assert rows[0]["title"] == "Café Société"
    assert rows[1]["title"] == 'Title, with "quotes" and comma'
    assert rows[1]["rating"] == "1"
    assert rows[1]["catalogue_page"] == "2"


def test_file_uses_utf8_bom_for_excel(tmp_path):
    path = export_to_csv(SAMPLE, tmp_path)
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")


def test_empty_dataset_writes_headers_only(tmp_path):
    path = export_to_csv([], tmp_path)
    headers, rows = read_rows(path)
    assert headers == config.CSV_COLUMNS
    assert rows == []


def test_timestamped_filename_is_dynamic(tmp_path):
    moment = datetime(2026, 12, 18, 14, 30, 0)
    assert build_timestamped_filename(moment) == "books_20261218_143000.csv"
    path = export_to_csv(SAMPLE, tmp_path, now=moment)
    assert path.name == "books_20261218_143000.csv"


def test_default_name_matches_pattern(tmp_path):
    path = export_to_csv(SAMPLE, tmp_path)
    assert path.name.startswith("books_") and path.suffix == ".csv"


def test_custom_filename_gets_csv_extension(tmp_path):
    assert export_to_csv(SAMPLE, tmp_path, filename="my_books").name == "my_books.csv"
    assert export_to_csv(SAMPLE, tmp_path, filename="other.CSV").name == "other.CSV"


@pytest.mark.parametrize("bad", ["", "   ", "a/b", "a\\b", "bad:name", "what?", "x."])
def test_invalid_filenames_rejected(bad):
    with pytest.raises(ValueError):
        sanitize_filename(bad)


def test_missing_output_directory_is_created(tmp_path):
    target = tmp_path / "nested" / "out"
    path = export_to_csv(SAMPLE, target)
    assert path.exists()


def test_extra_keys_ignored_and_missing_keys_blank(tmp_path):
    path = export_to_csv([{"title": "Only title", "surprise": "x"}], tmp_path)
    _, rows = read_rows(path)
    assert rows[0]["title"] == "Only title"
    assert rows[0]["price"] == ""
