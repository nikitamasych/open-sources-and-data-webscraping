from __future__ import annotations

import logging
import re
import time
from pathlib import Path
from datetime import datetime

import pandas as pd
import requests
from bs4 import BeautifulSoup


URL = "https://index.minfin.com.ua/ua/markets/fuel/dt/"
OUTPUT_DIR = Path("data")
CSV_PATH = OUTPUT_DIR / "lab3.csv"
LOG_PATH = OUTPUT_DIR / "lab3.log"
HEADERS = {"User-Agent": "Mozilla/5.0"}

PATTERN = re.compile(
    r"(?P<date>\d{2}\.\d{2}\.\d{4})\s+"
    r"(?P<weekday>Пн|Вт|Ср|Чт|Пт|Сб|Нд)\s+"
    r"(?P<price>\d+(?:[.,]\d+)?)\s*"
    r"(?P<change>[+-]?\d+(?:[.,]\d+)?)\s*"
    r"(?P<pct>[+-]?\d+(?:[.,]\d+)?)%"
)


def setup_logging() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler()],
    )


def fetch_html(url: str) -> str:
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    response.encoding = response.apparent_encoding or response.encoding
    return response.text


def parse_number(value: str) -> float:
    return float(value.replace(" ", "").replace("\xa0", "").replace(",", "."))


def extract_records(html: str) -> list[dict[str, object]]:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    records = []

    for match in PATTERN.finditer(text):
        date_text = match.group("date")
        dt = datetime.strptime(date_text, "%d.%m.%Y").date()

        records.append(
            {
                "date": dt.isoformat(),
                "weekday": match.group("weekday"),
                "price_uah": parse_number(match.group("price")),
                "change_uah": parse_number(match.group("change")),
                "change_pct": parse_number(match.group("pct")),
            }
        )

    deduped = []
    seen = set()
    for row in records:
        key = (row["date"], row["price_uah"], row["change_uah"], row["change_pct"])
        if key not in seen:
            seen.add(key)
            deduped.append(row)

    return deduped


def save_csv(rows: list[dict[str, object]]) -> None:
    df = pd.DataFrame(rows).sort_values("date")
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")


def main() -> None:
    setup_logging()
    start = time.perf_counter()

    html = fetch_html(URL)
    rows = extract_records(html)

    if not rows:
        raise RuntimeError("No data parsed")

    save_csv(rows)

    elapsed = time.perf_counter() - start
    logging.info("Source: %s", URL)
    logging.info("Records collected: %d", len(rows))
    logging.info("Saved CSV: %s", CSV_PATH.resolve())
    logging.info("Execution time: %.2f seconds", elapsed)


if __name__ == "__main__":
    main()
