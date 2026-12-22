"""
Generate figures from the summary tables created by 03_data_analysis.py.
Uses matplotlib only; no styling package is required.
"""
from __future__ import annotations

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"

def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES / name, dpi=180, bbox_inches="tight")
    plt.close(fig)

def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    overall_path = TABLES / "overall_status_summary.csv"
    yearly_path = TABLES / "yearly_status_summary.csv"
    country_path = TABLES / "country_status_summary.csv"
    coverage_path = TABLES / "yearly_data_coverage.csv"

    if not overall_path.exists():
        raise SystemExit("Summary tables not found. Run 03_data_analysis.py first.")

    overall = pd.read_csv(overall_path)
    status_cols = [c for c in ["blocked", "rewritten", "received", "unknown"] if c in overall.columns]
    totals = overall.groupby("status_group", dropna=False)[status_cols].sum() if "status_group" in overall.columns else None

    # Overall outcome counts across all test fields, shown by test field.
    by_test = overall.groupby("test_field")[status_cols].sum()
    ax = by_test.plot(kind="bar", figsize=(10, 6))
    ax.set_title("CAIDA Spoofer: reported outcomes by test")
    ax.set_xlabel("Test field")
    ax.set_ylabel("Number of reported outcomes")
    ax.tick_params(axis="x", rotation=20)
    save(ax.figure, "01_overall_status_distribution.png")

    if yearly_path.exists():
        yearly = pd.read_csv(yearly_path)
        if "year" in yearly.columns:
            trend = yearly.groupby("year")[["blocked", "rewritten", "received", "unknown"]].sum()
            ax = trend.plot(kind="line", marker="o", figsize=(10, 6))
            ax.set_title("Reported Spoofer outcomes by year")
            ax.set_xlabel("Year")
            ax.set_ylabel("Number of reported outcomes")
            save(ax.figure, "02_all_status_trends.png")

            blocked = yearly.groupby("year").agg(
                blocked=("blocked", "sum"),
                reported=("reported_outcomes", "sum")
            )
            blocked["blocked_pct"] = 100 * blocked["blocked"] / blocked["reported"].replace(0, pd.NA)
            ax = blocked["blocked_pct"].plot(kind="line", marker="o", figsize=(9, 5))
            ax.set_title("Blocked outcomes as a share of reported outcomes")
            ax.set_xlabel("Year")
            ax.set_ylabel("Blocked (%)")
            save(ax.figure, "03_blocked_trend_by_year.png")

    if country_path.exists():
        country = pd.read_csv(country_path)
        top = (country.groupby("country")
                      .agg(blocked=("blocked", "sum"), reported=("reported_outcomes", "sum"))
                      .sort_values("reported", ascending=False)
                      .head(15)
                      .sort_values("blocked"))
        ax = top["blocked"].plot(kind="barh", figsize=(9, 7))
        ax.set_title("Blocked outcomes in 15 countries with most reported outcomes")
        ax.set_xlabel("Blocked outcomes")
        ax.set_ylabel("Country code")
        save(ax.figure, "04_top_countries_blocked.png")

    if coverage_path.exists():
        coverage = pd.read_csv(coverage_path)
        yearly_coverage = coverage.groupby("year")["unique_sessions"].sum()
        ax = yearly_coverage.plot(kind="bar", figsize=(9, 5))
        ax.set_title("Measurement coverage by year (summed across test fields)")
        ax.set_xlabel("Year")
        ax.set_ylabel("Session-test observations")
        save(ax.figure, "05_data_coverage_by_year.png")

    print(f"Figures saved in {FIGURES}")

if __name__ == "__main__":
    main()
