"""
Validate and reshape CAIDA Spoofer session data.

Outputs:
    data/processed/spoofer_analysis_long.csv
    data/processed/data_quality_summary.csv

Important:
- 'unknown' remains a separate reported status.
- Missing outcomes remain missing; they are never converted to 'blocked'.
- The long table contains one row per session and test field with an available result.
"""
from __future__ import annotations

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "raw" / "spoofer_raw.csv"
OUT_DIR = ROOT / "data" / "processed"
LONG_OUT = OUT_DIR / "spoofer_analysis_long.csv"
QUALITY_OUT = OUT_DIR / "data_quality_summary.csv"

TEST_FIELDS = ["privatespoof", "routedspoof", "privatespoof6", "routedspoof6"]
REQUIRED_FIELDS = ["session", "timestamp", "country"]

def main():
    if not INPUT.exists():
        raise SystemExit(f"Input not found: {INPUT}. Run 01_download_spoofer.py or place the CSV there.")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(INPUT, low_memory=False)

    missing_columns = [c for c in REQUIRED_FIELDS if c not in df.columns]
    if missing_columns:
        raise SystemExit(f"Missing required columns: {missing_columns}")

    for col in TEST_FIELDS:
        if col not in df.columns:
            df[col] = pd.NA

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df["year"] = df["timestamp"].dt.year
    df["country"] = df["country"].astype("string").str.strip().str.lower()
    for col in ["asn4", "asn6"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    # Normalize harmless formatting differences without changing status meaning.
    for col in TEST_FIELDS:
        df[col] = (
            df[col].astype("string").str.strip().str.lower()
            .replace({"": pd.NA, "nan": pd.NA, "none": pd.NA})
        )

    quality_rows = []
    for col in TEST_FIELDS:
        counts = df[col].value_counts(dropna=False)
        for status, count in counts.items():
            quality_rows.append({
                "test_field": col,
                "status": "missing" if pd.isna(status) else str(status),
                "count": int(count),
                "percentage_of_sessions": round(100 * count / len(df), 4) if len(df) else 0,
            })
    pd.DataFrame(quality_rows).to_csv(QUALITY_OUT, index=False, encoding="utf-8-sig")

    id_cols = [c for c in [
        "@id", "session", "timestamp", "year", "country",
        "asn4", "asn6", "client4", "client6", "nat4", "nat6"
    ] if c in df.columns]

    long_df = df.melt(
        id_vars=id_cols,
        value_vars=TEST_FIELDS,
        var_name="test_field",
        value_name="status",
    )
    long_df = long_df.dropna(subset=["status"]).copy()
    long_df["ip_version"] = long_df["test_field"].str.endswith("6").map(
        {True: "IPv6", False: "IPv4"}
    )
    long_df["test_scope"] = long_df["test_field"].map({
        "privatespoof": "private",
        "routedspoof": "routed",
        "privatespoof6": "private",
        "routedspoof6": "routed",
    })
    long_df.to_csv(LONG_OUT, index=False, encoding="utf-8-sig")

    print(f"Input sessions: {len(df):,}")
    print(f"Long-format reported outcomes: {len(long_df):,}")
    print(f"Saved: {LONG_OUT}")
    print(f"Saved: {QUALITY_OUT}")

if __name__ == "__main__":
    main()
