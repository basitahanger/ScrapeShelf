"""CSV export with timestamped filenames."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

import config
from src.utils import get_logger

logger = get_logger("exporter")

_INVALID_FILENAME_CHARS = set('<>:"/\\|?*')


def build_timestamped_filename(now: Optional[datetime] = None) -> str:
    """Return a name like ``books_20261218_143000.csv`` using the current time."""
    moment = now or datetime.now()
    return f"{config.CSV_FILENAME_PREFIX}_{moment:%Y%m%d_%H%M%S}.csv"


def sanitize_filename(filename: str) -> str:
    """Validate a custom filename and make sure it ends in ``.csv``.

    Raises ``ValueError`` for empty names or names with characters that are
    not allowed in Windows filenames (including path separators).
    """
    name = (filename or "").strip()
    if not name:
        raise ValueError("Filename cannot be empty.")
    bad = sorted(set(name) & _INVALID_FILENAME_CHARS)
    if bad:
        raise ValueError(f"Filename contains invalid characters: {' '.join(bad)}")
    if name.endswith((".", " ")):
        raise ValueError("Filename cannot end with a dot or space.")
    if not name.lower().endswith(".csv"):
        name += ".csv"
    return name


def export_to_csv(
    records: Iterable[dict],
    output_dir: Optional[Path] = None,
    filename: Optional[str] = None,
    now: Optional[datetime] = None,
) -> Path:
    """Write ``records`` to a CSV file and return its path.

    * The output directory is created if needed.
    * Without ``filename`` a timestamped name is generated.
    * An empty dataset still produces a valid file containing only headers.
    * An existing file with the same custom name is overwritten.
    """
    directory = Path(output_dir) if output_dir else config.DATA_DIR
    directory.mkdir(parents=True, exist_ok=True)

    name = sanitize_filename(filename) if filename else build_timestamped_filename(now)
    output_path = directory / name

    rows = list(records)
    if not rows:
        logger.warning("Exporting an empty dataset to %s (headers only)", output_path)

    with output_path.open("w", newline="", encoding=config.CSV_ENCODING) as csv_file:
        writer = csv.DictWriter(
            csv_file, fieldnames=config.CSV_COLUMNS, extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(rows)

    logger.info("Wrote %s records to %s", len(rows), output_path)
    return output_path
