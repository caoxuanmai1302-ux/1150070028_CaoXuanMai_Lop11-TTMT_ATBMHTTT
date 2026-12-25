"""
Download public CAIDA Spoofer sessions through the Hydra JSON-LD API.

Usage:
    python scripts/01_download_spoofer.py
    python scripts/01_download_spoofer.py --after 2019-01-01 --before 2026-12-15

The script writes data/raw/spoofer_raw.csv and a small resume-state file.
It does not overwrite an existing CSV unless --overwrite is supplied.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import pandas as pd
import requests

API_URL = "https://api.spoofer.caida.org/sessions"
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CSV_PATH = RAW_DIR / "spoofer_raw.csv"
STATE_PATH = RAW_DIR / "download_state.json"

def parse_args():
    p = argparse.ArgumentParser(description="Download CAIDA Spoofer public sessions.")
    p.add_argument("--after", default="2019-01-01", help="Start date (inclusive), YYYY-MM-DD.")
    p.add_argument("--before", default="2026-12-15", help="End date (API before boundary), YYYY-MM-DD.")
    p.add_argument("--page-size", type=int, default=1000)
    p.add_argument("--pause", type=float, default=0.15, help="Pause between requests.")
    p.add_argument("--overwrite", action="store_true", help="Replace existing output.")
    return p.parse_args()

def main():
    args = parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if CSV_PATH.exists() and not args.overwrite:
        raise SystemExit(
            f"{CSV_PATH} already exists. Keep it and stop, or rerun with --overwrite."
        )

    session = requests.Session()
    session.headers.update({"Accept": "application/ld+json, application/json",
                            "User-Agent": "CAIDA-Spoofer-SAV-Research/1.0"})
    page = 1
    total_rows = 0
    first_write = True
    state = {
        "api": API_URL,
        "after": args.after,
        "before": args.before,
        "page_size": args.page_size,
        "last_completed_page": 0,
        "rows_written": 0,
    }

    while True:
        params = {
            "timestamp[after]": args.after,
            "timestamp[before]": args.before,
            "itemsPerPage": args.page_size,
            "page": page,
        }
        response = session.get(API_URL, params=params, timeout=90)
        response.raise_for_status()
        payload = response.json()

        members = payload.get("hydra:member")
        if members is None:
            # Defensive fallback for API responses that wrap records differently.
            members = payload.get("member", payload.get("items", []))
        if not members:
            break

        frame = pd.json_normalize(members)
        frame.to_csv(
            CSV_PATH,
            mode="w" if first_write else "a",
            header=first_write,
            index=False,
            encoding="utf-8-sig",
        )
        first_write = False
        total_rows += len(frame)

        state["last_completed_page"] = page
        state["rows_written"] = total_rows
        STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")

        print(f"Page {page}: {len(frame):,} records | total {total_rows:,}")
        if len(members) < args.page_size:
            break
        page += 1
        time.sleep(args.pause)

    if total_rows == 0:
        print("No records returned. Check the date range or API response.")
    else:
        print(f"Completed: {total_rows:,} records saved to {CSV_PATH}")

if __name__ == "__main__":
    main()
