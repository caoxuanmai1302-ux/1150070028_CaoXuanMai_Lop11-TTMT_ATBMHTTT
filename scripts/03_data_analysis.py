"""
Create descriptive summaries from the cleaned CAIDA Spoofer long table.

Outputs are descriptive counts and percentages. blocked_pct_of_reported uses
all non-missing reported categories (including 'unknown') as its denominator.
"""
from __future__ import annotations

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "processed" / "spoofer_analysis_long.csv"
OUT = ROOT / "results" / "tables"
STATUSES = ["blocked", "rewritten", "received", "unknown"]

def summarize(group_cols, frame):
    grouped = frame.groupby(group_cols + ["status"], dropna=False).size().unstack("status", fill_value=0)
    for status in STATUSES:
        if status not in grouped.columns:
            grouped[status] = 0
    grouped["reported_outcomes"] = grouped[STATUSES].sum(axis=1)
    grouped["blocked_pct_of_reported"] = (
        100 * grouped["blocked"] / grouped["reported_outcomes"].replace(0, pd.NA)
    ).round(3)
    grouped = grouped.reset_index()
    return grouped

def main():
    if not INPUT.exists():
        raise SystemExit(f"Input not found: {INPUT}. Run 02_data_cleaning.py first.")
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(INPUT, low_memory=False)

    # Overall distribution by test field and IP version.
    overall = summarize(["test_field", "ip_version", "test_scope"], df)
    overall.to_csv(OUT / "overall_status_summary.csv", index=False, encoding="utf-8-sig")

    if "year" in df.columns:
        yearly = summarize(["year", "test_field", "ip_version", "test_scope"], df.dropna(subset=["year"]))
        yearly.to_csv(OUT / "yearly_status_summary.csv", index=False, encoding="utf-8-sig")

        coverage = (
            df.groupby(["year", "test_field"])
              .agg(reported_outcomes=("status", "size"),
                   unique_sessions=("session", "nunique"))
              .reset_index()
        )
        coverage.to_csv(OUT / "yearly_data_coverage.csv", index=False, encoding="utf-8-sig")

    if "country" in df.columns:
        country = summarize(["country", "test_field", "ip_version", "test_scope"], df.dropna(subset=["country"]))
        country.to_csv(OUT / "country_status_summary.csv", index=False, encoding="utf-8-sig")

    asn_col = "asn6" if "asn6" in df.columns else None
    # Each test family is mapped to its corresponding ASN field.
    asn_frames = []
    for field, asn_field in [
        ("privatespoof", "asn4"), ("routedspoof", "asn4"),
        ("privatespoof6", "asn6"), ("routedspoof6", "asn6")
    ]:
        if asn_field not in df.columns:
            continue
        part = df[df["test_field"] == field].dropna(subset=[asn_field]).copy()
        if part.empty:
            continue
        part[asn_field] = part[asn_field].astype("Int64").astype("string")
        summary = summarize([asn_field, "test_field", "ip_version", "test_scope"], part)
        summary = summary.rename(columns={asn_field: "asn"})
        asn_frames.append(summary)
    if asn_frames:
        pd.concat(asn_frames, ignore_index=True).to_csv(
            OUT / "asn_status_summary.csv", index=False, encoding="utf-8-sig"
        )

    print(f"Analysis complete. Tables saved in {OUT}")

if __name__ == "__main__":
    main()
