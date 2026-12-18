# ScrapeShelf

A beginner-friendly Python web scraper that collects book data from
[books.toscrape.com](https://books.toscrape.com/) (a website built for scraping
practice) and saves it as a CSV file.

It was built for the Angela Yu *100 Days of Python* assignment:

> "Using what you have learnt about web scraping, scrape a website for data that
> you are interested in. Try to build a CSV with the scraped data."

## Features

- Scrapes the **complete catalogue** (50 pages, 1,000 books) or a **selected number of pages**
- Extracts `title`, `price`, `rating`, `availability`, `product_url`, `catalogue_page`
- Follows each page's "next" link, so it stops automatically at the last page (with loop protection)
- Cleans data: whitespace, prices, ratings (1-5), availability, absolute URLs
- Removes duplicates by product URL
- Timeouts, limited retries with back-off, polite delay between pages
- Timestamped CSV files (`utf-8-sig`, opens correctly in Excel and Google Sheets)
- Optional custom CSV filename
- Log file in `logs/`
- Automated tests that run without internet access

## Technology stack

Python 3.10+, Requests, BeautifulSoup4, `csv`, `logging`, `datetime`, `pathlib`, Pytest.
No Selenium, databases, API keys or paid services.

## Project architecture

```
ScrapeShelf/
├── src/
│   ├── scraper.py    # HTTP requests, retries, pagination, workflow
│   ├── parser.py     # HTML -> book records (BeautifulSoup)
│   ├── exporter.py   # CSV writing, timestamped filenames
│   └── utils.py      # cleaning, validation, de-duplication, logging
├── data/             # CSV output (generated files are git-ignored)
├── logs/             # scrapeshelf.log
├── tests/            # pytest tests (parser, exporter, scraper, utils)
├── config.py         # URL, headers, timeouts, retries, delay, paths
├── main.py           # command-line menu
├── requirements.txt
└── README.md
```

Business logic (`src/`) is separate from the command-line interface (`main.py`).
The scraper reports progress through a callback, so it has no `print` calls.

## Installation (Windows)

Open a terminal in the extracted `ScrapeShelf` folder.

```
python -m venv .venv
```

Activate the environment:

- Command Prompt: `.venv\Scripts\activate`
- PowerShell: `.\.venv\Scripts\Activate.ps1`

If PowerShell blocks the script, run this once, then activate again:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

Install dependencies:

```
python -m pip install -r requirements.txt
```

## Running the application

```
python main.py
```

```
========================================
             SCRAPESHELF
       PYTHON WEB SCRAPING TOOL
========================================

Choose an option:

1. Scrape the complete catalogue
2. Scrape a selected number of pages
3. Exit
```

- **1** scrapes every page (about 50 pages; with the 1-second polite delay this takes roughly a minute).
- **2** asks how many pages to scrape.
- Before scraping you may type a CSV filename, or press Enter for an automatic timestamped name.
- Invalid input is rejected and re-requested. After each run the menu returns so you can scrape again.

Run the tests:

```
python -m pytest -v
```

## CSV output

Files are saved in `data/`, e.g. `data/books_20261218_143000.csv`
(`books_YYYYMMDD_HHMMSS.csv`, generated from the current time).
A custom name gets `.csv` added if missing and overwrites an existing file of the same name.
If no books are collected, no file is written.

| Column | Meaning |
|---|---|
| title | Full book title |
| price | Numeric price in GBP, two decimals (the site lists prices in £) |
| rating | 1-5 (from the star-rating class) |
| availability | e.g. `In stock` |
| product_url | Absolute URL of the book's page |
| catalogue_page | Listing page the book was found on |

Example records (illustrative format):

```
title,price,rating,availability,product_url,catalogue_page
Example Book One,12.50,3,In stock,https://books.toscrape.com/catalogue/example-book-one_1/index.html,1
Example Book Two,45.99,5,In stock,https://books.toscrape.com/catalogue/example-book-two_2/index.html,1
```

## Configuration

Edit `config.py` to change the base URL, `REQUEST_DELAY_SECONDS`, `REQUEST_TIMEOUT_SECONDS`,
`MAX_RETRIES`, output folders, CSV columns or logging.

## Troubleshooting

- **`python` is not recognised**: install Python 3.10+ from python.org and tick "Add Python to PATH".
- **`ModuleNotFoundError`**: activate the virtual environment and run `python -m pip install -r requirements.txt`; run commands from the project root.
- **PowerShell cannot activate the venv**: see the execution-policy command above, or use Command Prompt.
- **Connection errors**: check your internet connection or firewall/proxy. The scraper retries 3 times, then reports the error and keeps pages already collected. Details are in `logs/scrapeshelf.log`.
- **Excel shows odd characters**: files use UTF-8 with a BOM, which Excel handles. In Google Sheets use File > Import.

## Future improvements

- Scrape category pages and individual product pages (description, UPC, tax)
- Command-line arguments (`--pages 5 --output books.csv`)
- JSON/Excel export
- Resume interrupted runs
