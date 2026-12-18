"""Central configuration for ScrapeShelf.

Change values here to adjust the website, request behaviour, output
locations or logging without touching the rest of the code.
"""

from pathlib import Path

# --- Paths (all relative to the project root, so they work on Windows) ---
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"

# --- Target website ---
BASE_URL = "https://books.toscrape.com/"

# --- HTTP settings ---
REQUEST_HEADERS = {
    "User-Agent": (
        "ScrapeShelf/1.0 (educational web scraping project; "
        "+https://books.toscrape.com/)"
    ),
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}
REQUEST_TIMEOUT_SECONDS = 10      # give up on a single request after this long
MAX_RETRIES = 3                   # attempts per page (including the first)
RETRY_BACKOFF_SECONDS = 2.0       # wait 2s, 4s, ... between failed attempts
REQUEST_DELAY_SECONDS = 1.0       # polite pause between catalogue pages

# --- Pagination safety ---
# books.toscrape.com has 50 catalogue pages; this cap prevents runaway loops.
MAX_CATALOGUE_PAGES = 100

# --- CSV output ---
CSV_COLUMNS = [
    "title",
    "price",
    "rating",
    "availability",
    "product_url",
    "catalogue_page",
]
CSV_ENCODING = "utf-8-sig"        # BOM lets Excel detect UTF-8 correctly
CSV_FILENAME_PREFIX = "books"

# --- Logging ---
LOG_FILE_NAME = "scrapeshelf.log"
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
