from __future__ import annotations

import logging
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://bank.gov.ua/NBU_Exchange/exchange_site"
OUTPUT_DIR = Path("data")
CSV_PATH = OUTPUT_DIR / "lab4.csv"
LOG_PATH = OUTPUT_DIR / "lab4.log"

START_DATE = "2026-02-01"
END_DATE = "2026-04-30"

WEEKDAYS = {
    "Mon": "Пн", "Tue": "Вт", "Wed": "Ср",
    "Thu": "Чт", "Fri": "Пт", "Sat": "Сб", "Sun": "Нд"
}


def setup():
    OUTPUT_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler()],
    )


def collect(start_date: str, end_date: str) -> list[dict]:
    start_str = datetime.strptime(start_date, "%Y-%m-%d").strftime("%Y%m%d")
    end_str = datetime.strptime(end_date, "%Y-%m-%d").strftime("%Y%m%d")

    params = {
        "start": start_str,
        "end": end_str,
        "valcode": "USD",
        "json": ""
    }

    try:
        r = requests.get(BASE_URL, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        logging.error("Failed to fetch data: %s", e)
        return []

    rows = []
    for item in data:
        dt = datetime.strptime(item["exchangedate"], "%d.%m.%Y")
        rows.append({
            "date": dt.strftime("%Y-%m-%d"),
            "weekday": WEEKDAYS[dt.strftime("%a")],
            "usd_uah": item["rate"]
        })

    return rows


def transform(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows).sort_values("date")

    df["change_uah"] = df["usd_uah"].diff()
    df["change_pct"] = df["usd_uah"].pct_change() * 100

    df = df.dropna().reset_index(drop=True)

    df["usd_uah"] = df["usd_uah"].round(4)
    df["change_uah"] = df["change_uah"].round(4)
    df["change_pct"] = df["change_pct"].round(4)

    return df


def save(df: pd.DataFrame):
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")


def main():
    setup()
    start = time.perf_counter()

    rows = collect(START_DATE, END_DATE)

    if not rows:
        raise RuntimeError("No data from API")

    df = transform(rows)
    save(df)

    elapsed = time.perf_counter() - start

    logging.info("Source: %s", BASE_URL)
    logging.info("Records collected: %d", len(rows))
    logging.info("Saved CSV: %s", CSV_PATH.resolve())
    logging.info("Execution time: %.2f seconds", elapsed)


if __name__ == "__main__":
    main()
