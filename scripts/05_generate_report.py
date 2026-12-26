from __future__ import annotations

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "results" / "tables"
OUTPUT = ROOT / "results" / "summary_report.md"

STATUSES = ["blocked", "rewritten", "received", "unknown"]
STATUS_LABELS = {
    "blocked": "Blocked (Đã chặn)",
    "rewritten": "Rewritten (Ghi đè)",
    "received": "Received (Nhận được)",
    "unknown": "Unknown (Không rõ)",
}
FIELD_ORDER = ["privatespoof", "routedspoof", "privatespoof6", "routedspoof6"]


def fmt_int(val: float | int) -> str:
    return f"{int(round(float(val))):,}"


def main() -> None:
    overall_path = TABLES / "overall_status_summary.csv"
    if not overall_path.exists():
        raise SystemExit(
            "Không tìm thấy results/tables/overall_status_summary.csv. "
            "Hãy chạy scripts/03_data_analysis.py trước."
        )

    df = pd.read_csv(overall_path)
    totals = {s: int(df[s].sum()) if s in df.columns else 0 for s in STATUSES}
    reported = sum(totals.values())
    blocked_share = (100.0 * totals["blocked"] / reported) if reported else 0.0

    # Lấy thông tin giai đoạn năm từ yearly_status_summary.csv nếu có
    year_range = "—"
    yearly_path = TABLES / "yearly_status_summary.csv"
    if yearly_path.exists():
        try:
            ydf = pd.read_csv(yearly_path)
            if "year" in ydf.columns and not ydf["year"].dropna().empty:
                min_y = int(ydf["year"].min())
                max_y = int(ydf["year"].max())
                year_range = f"{min_y}–{max_y}"
        except Exception:
            pass

    # Lấy thông tin kiểm toán dữ liệu từ data/processed/data_audit_summary.csv nếu có
    audit_map: dict[str, float] = {}
    audit_path = PROCESSED / "data_audit_summary.csv"
    if audit_path.exists():
        try:
            adf = pd.read_csv(audit_path)
            if {"metric", "value"}.issubset(adf.columns):
                audit_map = {
                    str(m): float(v)
                    for m, v in zip(adf["metric"], adf["value"])
                    if pd.notna(v)
                }
        except Exception:
            pass

    # Tính khoảng độ bao phủ IPv4 vs IPv6 nếu bảng yearly_data_coverage.csv có cột coverage_pct
    coverage_note = (
        "- Độ bao phủ giữa IPv4 và IPv6 khác nhau đáng kể; cần cân nhắc quy mô mẫu trước khi so sánh."
    )
    cov_path = TABLES / "yearly_data_coverage.csv"
    if cov_path.exists():
        try:
            cdf = pd.read_csv(cov_path)
            if {"coverage_pct", "ip_version"}.issubset(cdf.columns):
                c4 = cdf[cdf["ip_version"] == "IPv4"]["coverage_pct"]
                c6 = cdf[cdf["ip_version"] == "IPv6"]["coverage_pct"]
                if not c4.empty and not c6.empty:
                    coverage_note = (
                        f"- Độ bao phủ của IPv4 (~{c4.min():.0f}–{c4.max():.0f}%) cao hơn rất nhiều "
                        f"so với IPv6 (~{c6.min():.0f}–{c6.max():.0f}%), cần cân nhắc quy mô mẫu trước khi so sánh."
                    )
        except Exception:
            pass

    lines = [
        "# Báo cáo tóm tắt phân tích CAIDA Spoofer – Source Address Validation (SAV)",
        "",
        f"- **Giai đoạn dữ liệu**: {year_range}",
    ]

    if "unique_sessions" in audit_map:
        lines.append(
            f"- **Tổng số phiên đo (unique sessions)**: {fmt_int(audit_map['unique_sessions'])}"
        )
    if "duplicate_sessions" in audit_map or "invalid_timestamps" in audit_map:
        dup = fmt_int(audit_map.get("duplicate_sessions", 0))
        inv = fmt_int(audit_map.get("invalid_timestamps", 0))
        lines.append(f"- **Phiên trùng lặp / mốc thời gian lỗi**: {dup} / {inv}")

    lines.append(f"- **Tổng số kết quả quan sát hợp lệ (long format)**: {fmt_int(reported)}")

    if "countries" in audit_map:
        lines.append(
            f"- **Số quốc gia / vùng lãnh thổ**: {fmt_int(audit_map['countries'])}"
        )
    elif (TABLES / "country_status_summary.csv").exists():
        try:
            cdf_cnt = pd.read_csv(TABLES / "country_status_summary.csv")
            if "country" in cdf_cnt.columns:
                lines.append(
                    f"- **Số quốc gia / vùng lãnh thổ**: {fmt_int(cdf_cnt['country'].nunique())}"
                )
        except Exception:
            pass

    if "unique_ipv4_asn" in audit_map or "unique_ipv6_asn" in audit_map:
        a4 = fmt_int(audit_map.get("unique_ipv4_asn", 0))
        a6 = fmt_int(audit_map.get("unique_ipv6_asn", 0))
        lines.append(f"- **Số ASN duy nhất**: {a4} (IPv4) / {a6} (IPv6)")

    lines += [
        "",
        "## 1. Tổng hợp kết quả theo trạng thái",
        "",
        "| Trạng thái | Số lượng | Tỷ lệ trên tổng hợp lệ (%) |",
        "|---|---:|---:|",
    ]

    for status in STATUSES:
        count = totals[status]
        pct = (100.0 * count / reported) if reported else 0.0
        lines.append(f"| {STATUS_LABELS[status]} | {fmt_int(count)} | {pct:.2f}% |")

    lines += [
        f"| **Tổng kết quả hợp lệ** | **{fmt_int(reported)}** | **100.00%** |",
        "",
        f"Tỷ lệ kết quả `blocked` chiếm **{blocked_share:.2f}%** trên tổng số kết quả hợp lệ không thiếu trong cả bốn trường phép thử.",
        "",
        "## 2. Phân bố theo từng loại phép thử",
        "",
        "| Trường phép thử | IP | Phạm vi | Blocked | Rewritten | Received | Unknown | Tổng hợp lệ | Blocked (%) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]

    # Sắp xếp đúng thứ tự chuẩn
    present = [f for f in FIELD_ORDER if f in set(df["test_field"].astype(str))]
    if present:
        df_sorted = df.copy()
        df_sorted["test_field"] = pd.Categorical(
            df_sorted["test_field"].astype(str),
            categories=present + [f for f in df["test_field"].astype(str).unique() if f not in present],
            ordered=True,
        )
        df_sorted = df_sorted.sort_values("test_field")
    else:
        df_sorted = df

    for _, row in df_sorted.iterrows():
        field = str(row.get("test_field", "—"))
        ip_ver = str(row.get("ip_version", "IPv6" if field.endswith("6") else "IPv4"))
        scope = str(
            row.get(
                "test_scope",
                row.get("test_type", "routed" if "routed" in field else "private"),
            )
        )
        vals = {s: int(row[s]) if s in df.columns and pd.notna(row[s]) else 0 for s in STATUSES}
        rep = int(row["reported_outcomes"]) if "reported_outcomes" in df.columns and pd.notna(row["reported_outcomes"]) else sum(vals.values())
        bpct = (
            float(row["blocked_pct_of_reported"])
            if "blocked_pct_of_reported" in df.columns and pd.notna(row["blocked_pct_of_reported"])
            else ((100.0 * vals["blocked"] / rep) if rep else 0.0)
        )
        lines.append(
            f"| `{field}` | {ip_ver} | {scope} | {fmt_int(vals['blocked'])} | "
            f"{fmt_int(vals['rewritten'])} | {fmt_int(vals['received'])} | "
            f"{fmt_int(vals['unknown'])} | {fmt_int(rep)} | {bpct:.2f}% |"
        )

    lines += [
        "",
        "## 3. Diễn giải và giới hạn phương pháp",
        "",
        "- `unknown` được giữ thành một nhóm riêng biệt và **không** được gộp vào `blocked`.",
        "- Các giá trị thiếu (missing) không được tự động gán thành trạng thái nào và bị loại khỏi mẫu số.",
        "- Dữ liệu CAIDA Spoofer là dữ liệu đo lường cộng đồng, không phải cuộc điều tra toàn bộ Internet.",
        "- Nhiều phiên đo có thể đến từ cùng một mạng/ASN; không mặc định xem mọi phiên là quan sát độc lập.",
        coverage_note,
        "- Các số liệu mô tả này không tự chứng minh quan hệ nhân quả giữa áp lực đồng cấp/phối hợp cộng đồng và mức độ triển khai SAV.",
        "- Kết quả công khai từ Spoofer không nên được diễn giải như phép đo đầy đủ về inbound SAV nếu nguồn dữ liệu không hỗ trợ.",
        "",
        "## 4. Tệp kết quả đã tạo",
        "",
        "- **Bảng CSV (`results/tables/`)**: `overall_status_summary.csv`, `yearly_status_summary.csv`, `yearly_data_coverage.csv`, `country_status_summary.csv`, `asn_status_summary.csv`",
        "- **Biểu đồ PNG (`results/figures/`)**:",
        "  - `01_overall_status_distribution.png`",
        "  - `02_all_status_trends.png`",
        "  - `03_blocked_trend_by_year.png`",
        "  - `04_top_countries_blocked.png`",
        "  - `05_data_coverage_by_year.png`",
        "",
        "## 5. Tài liệu tham khảo",
        "",
        "- CAIDA Spoofer: https://spoofer.caida.org/",
        "- API công khai: https://api.spoofer.caida.org/sessions",
        "- Collier, B., & Clayton, R. (2025). *Peer(ing) Pressure: A Cybersecurity Intervention at Global Scale in the Internet Infrastructure*. Journal of Cybersecurity. https://doi.org/10.1093/cybsec/tyaf014",
        "",
    ]

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Đã lưu báo cáo tiếng Việt tại: {OUTPUT}")


if __name__ == "__main__":
    main()
