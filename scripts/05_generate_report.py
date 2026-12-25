"""
Create a concise Markdown analysis report from generated summary tables.
This is a descriptive report, not a causal evaluation of community intervention.
"""
from __future__ import annotations

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "results" / "tables"
OUTPUT = ROOT / "results" / "summary_report.md"

def main():
    overall_path = TABLES / "overall_status_summary.csv"
    if not overall_path.exists():
        raise SystemExit("Run 03_data_analysis.py before generating the report.")

    df = pd.read_csv(overall_path)
    statuses = ["blocked", "rewritten", "received", "unknown"]
    totals = {s: int(df[s].sum()) if s in df.columns else 0 for s in statuses}
    reported = sum(totals.values())
    blocked_share = (100 * totals["blocked"] / reported) if reported else 0

    lines = [
        "# CAIDA Spoofer – Descriptive Analysis",
        "",
        "## Overall reported outcomes",
        "",
        "| Status | Count |",
        "|---|---:|",
    ]
    for status, count in totals.items():
        lines.append(f"| {status} | {count:,} |")
    lines += [
        f"| **Total reported outcomes** | **{reported:,}** |",
        "",
        f"Blocked outcomes account for {blocked_share:.2f}% of all non-missing reported outcomes in the summarized test fields.",
        "",
        "## Interpretation and limitations",
        "",
        "- `unknown` is retained as its own reported category and is not counted as `blocked`.",
        "- Missing outcomes are excluded from the reported-outcome denominator.",
        "- The dataset consists of crowdsourced measurements and is not a census of all Internet networks.",
        "- Repeated observations from the same network or autonomous system should not be treated as fully independent.",
        "- These descriptive statistics do not establish that community coordination or peer pressure caused changes in SAV deployment.",
        "- Public Spoofer results should not be described as a complete measurement of inbound SAV unless the specific measurement source supports that claim.",
        "",
        "## Generated files",
        "",
        "See `results/tables/` for the overall, yearly, country, ASN and data-coverage summaries, and `results/figures/` for plots.",
        "",
    ]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Report saved to {OUTPUT}")

if __name__ == "__main__":
    main()
