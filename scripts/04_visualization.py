from __future__ import annotations

from pathlib import Path
import math

import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, Patch

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"

STATUS_ORDER = ["blocked", "rewritten", "received", "unknown"]
STATUS_COLORS = {
    "blocked": "#0f766e",
    "rewritten": "#d97706",
    "received": "#dc2626",
    "unknown": "#64748b",
}
STATUS_LABELS = {
    "blocked": "Blocked (Đã chặn)",
    "rewritten": "Rewritten (Ghi đè)",
    "received": "Received (Nhận được)",
    "unknown": "Unknown (Không rõ)",
}
FIELD_ORDER = ["privatespoof", "routedspoof", "privatespoof6", "routedspoof6"]

TEXT_DARK = "#0f172a"
TEXT_BODY = "#334155"
TEXT_MUTED = "#64748b"
GRID_COLOR = "#e2e8f0"
AXIS_COLOR = "#94a3b8"
ACCENT_TEAL = "#0f766e"
IPV4_BAR = "#0f766e"
IPV6_BAR = "#2563eb"
IPV4_LINE = "#0284c7"
IPV6_LINE = "#7c3aed"


def configure_style() -> None:
    """Cấu hình font hỗ trợ tiếng Việt và phong cách vẽ hiện đại cho matplotlib."""
    available = {f.name for f in font_manager.fontManager.ttflist}
    preferred_fonts = [
        "Noto Sans",
        "Segoe UI",
        "Arial",
        "DejaVu Sans",
        "Liberation Sans",
    ]
    chosen = [f for f in preferred_fonts if f in available]
    if not chosen:
        chosen = ["DejaVu Sans"]

    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": chosen,
        "axes.unicode_minus": False,
        "figure.facecolor": "#ffffff",
        "axes.facecolor": "#ffffff",
        "savefig.facecolor": "#ffffff",
        "axes.edgecolor": AXIS_COLOR,
        "axes.linewidth": 0.9,
        "xtick.color": TEXT_BODY,
        "ytick.color": TEXT_BODY,
        "text.color": TEXT_DARK,
        "legend.frameon": False,
    })


def fmt_k(val: float) -> str:
    """Định dạng số ngắn gọn kiểu 460k, 1.0M, 837."""
    if pd.isna(val):
        return "0"
    if val >= 1_000_000:
        return f"{val / 1_000_000:.1f}M"
    if val >= 1_000:
        return f"{round(val / 1_000):.0f}k"
    return f"{round(val):.0f}"


def fmt_int(val: float) -> str:
    return f"{int(round(val)):,}"


def nice_max(val: float) -> float:
    if val <= 0:
        return 10.0
    exp = 10 ** math.floor(math.log10(val))
    frac = val / exp
    if frac <= 1:
        return 1 * exp
    if frac <= 2:
        return 2 * exp
    if frac <= 2.5:
        return 2.5 * exp
    if frac <= 5:
        return 5 * exp
    return 10 * exp


def get_source_caption() -> str:
    """Tự động lấy số phiên và số quan sát từ bảng kiểm toán nếu có."""
    audit_path = ROOT / "data" / "processed" / "data_audit_summary.csv"
    if audit_path.exists():
        try:
            audit = pd.read_csv(audit_path)
            kv = dict(zip(audit["metric"], audit["value"]))
            sessions = fmt_int(float(kv.get("unique_sessions", 0)))
            obs = fmt_int(float(kv.get("long_format_observed_results", 0)))
            if kv.get("unique_sessions", 0) and kv.get("long_format_observed_results", 0):
                return (
                    f"Nguồn: Dữ liệu công khai CAIDA Spoofer · {sessions} phiên đo "
                    f"· {obs} kết quả quan sát hợp lệ"
                )
        except Exception:
            pass
    return "Nguồn: Dữ liệu công khai CAIDA Spoofer (https://spoofer.caida.org/)"


def create_canvas(
    figsize: tuple[float, float],
    title: str,
    subtitle: str,
    source_caption: str,
    legend_handles: list[Patch] | None = None,
    rect: tuple[float, float, float, float] = (0.075, 0.115, 0.96, 0.80),
) -> tuple[plt.Figure, plt.Axes]:
    """Tạo khung biểu đồ thống nhất: dải màu teal phía trên, tiêu đề, phụ đề, legend và footer."""
    fig = plt.figure(figsize=figsize, dpi=200)

    # Dải màu nhấn trên cùng
    fig.add_artist(
        Rectangle(
            (0.0, 0.992),
            1.0,
            0.008,
            transform=fig.transFigure,
            facecolor=ACCENT_TEAL,
            edgecolor="none",
            zorder=10,
        )
    )

    fig.text(
        0.045,
        0.94,
        title,
        fontsize=18,
        fontweight="bold",
        color=TEXT_DARK,
        va="top",
    )
    fig.text(
        0.045,
        0.897,
        subtitle,
        fontsize=11,
        color="#475569",
        va="top",
    )

    if legend_handles:
        fig.legend(
            handles=legend_handles,
            loc="upper left",
            bbox_to_anchor=(0.042, 0.865),
            ncol=len(legend_handles),
            fontsize=10.5,
            handlelength=1.2,
            handleheight=1.1,
            columnspacing=2.0,
            borderpad=0.2,
        )

    fig.text(
        0.045,
        0.022,
        source_caption,
        fontsize=9.2,
        color=TEXT_MUTED,
        va="bottom",
    )

    left, bottom, right, top = rect
    ax = fig.add_axes([left, bottom, right - left, top - bottom])
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color(AXIS_COLOR)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.tick_params(axis="y", length=0, pad=8, labelsize=10)
    ax.tick_params(axis="x", length=0, pad=10, labelsize=10.5)
    return fig, ax


def save(fig: plt.Figure, name: str) -> None:
    out_path = FIGURES / name
    fig.savefig(out_path, dpi=200, facecolor="#ffffff")
    plt.close(fig)
    print(f"Đã lưu: {out_path.relative_to(ROOT)}")


def ensure_wide(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    """Chuyển sang dạng rộng nếu bảng đang ở dạng dài (status/count)."""
    if all(s in df.columns for s in STATUS_ORDER):
        out = df.copy()
        if "reported_outcomes" not in out.columns:
            out["reported_outcomes"] = out[STATUS_ORDER].sum(axis=1)
        return out

    if {"status", "count"}.issubset(df.columns):
        piv = (
            df.groupby(group_cols + ["status"], dropna=False)["count"]
            .sum()
            .unstack("status", fill_value=0)
            .reset_index()
        )
        for s in STATUS_ORDER:
            if s not in piv.columns:
                piv[s] = 0
        piv["reported_outcomes"] = piv[STATUS_ORDER].sum(axis=1)
        return piv

    return df.copy()


def plot_01_overall(overall: pd.DataFrame, source_caption: str) -> None:
    df = ensure_wide(overall, ["test_field", "ip_version", "test_scope"])
    agg = df.groupby("test_field", as_index=False)[STATUS_ORDER + ["reported_outcomes"]].sum()
    present_order = [f for f in FIELD_ORDER if f in set(agg["test_field"])]
    if present_order:
        agg["test_field"] = pd.Categorical(agg["test_field"], categories=present_order, ordered=True)
        agg = agg.sort_values("test_field").reset_index(drop=True)

    handles = [
        Patch(facecolor=STATUS_COLORS[s], edgecolor="none", label=STATUS_LABELS[s])
        for s in STATUS_ORDER
    ]
    fig, ax = create_canvas(
        figsize=(13.5, 7.8),
        title="Phân bố kết quả đo lường CAIDA Spoofer theo loại phép thử",
        subtitle="Số lượng kết quả hợp lệ không thiếu theo từng trạng thái (giữ riêng trạng thái unknown)",
        source_caption=source_caption,
        legend_handles=handles,
        rect=(0.075, 0.145, 0.96, 0.78),
    )

    max_val = nice_max(float(agg[STATUS_ORDER].to_numpy().max()))
    ax.set_ylim(0, max_val * 1.08)
    ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(5))
    ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: fmt_k(v)))
    ax.grid(axis="y", color=GRID_COLOR, linewidth=0.9)

    n_groups = len(agg)
    bar_w = 0.165
    gap = 0.025
    total_w = 4 * bar_w + 3 * gap
    x_positions = list(range(n_groups))

    for si, status in enumerate(STATUS_ORDER):
        offset = -total_w / 2 + si * (bar_w + gap) + bar_w / 2
        xs = [x + offset for x in x_positions]
        vals = agg[status].astype(float).tolist()
        bars = ax.bar(
            xs,
            vals,
            width=bar_w,
            color=STATUS_COLORS[status],
            edgecolor="none",
            zorder=3,
        )
        for bar, val in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val + max_val * 0.015,
                fmt_k(val),
                ha="center",
                va="bottom",
                fontsize=8.6,
                fontweight="bold",
                color=TEXT_BODY,
            )

    ax.set_xticks(x_positions)
    ax.set_xticklabels(agg["test_field"].astype(str).tolist(), fontsize=11.5, fontweight="bold")

    # Dòng chú thích IP · scope · blocked % dưới tên từng phép thử
    meta_lookup = {}
    if {"test_field", "ip_version"}.issubset(df.columns):
        scope_col = "test_scope" if "test_scope" in df.columns else ("test_type" if "test_type" in df.columns else None)
        for _, r in df.drop_duplicates("test_field").iterrows():
            scope = r[scope_col] if scope_col else ("routed" if "routed" in str(r["test_field"]) else "private")
            meta_lookup[str(r["test_field"])] = (str(r["ip_version"]), str(scope))

    for idx, row in agg.iterrows():
        field = str(row["test_field"])
        ip_ver, scope = meta_lookup.get(
            field,
            ("IPv6" if field.endswith("6") else "IPv4", "routed" if "routed" in field else "private"),
        )
        pct = (100.0 * row["blocked"] / row["reported_outcomes"]) if row["reported_outcomes"] else 0.0
        ax.text(
            idx,
            -max_val * 0.095,
            f"{ip_ver} · {scope} · blocked {pct:.1f}%",
            ha="center",
            va="top",
            fontsize=9.0,
            color=TEXT_MUTED,
        )

    save(fig, "01_overall_status_distribution.png")


def plot_02_yearly_trends(yearly: pd.DataFrame, source_caption: str) -> None:
    df = ensure_wide(yearly, ["year", "ip_version", "test_type" if "test_type" in yearly.columns else "test_scope"])
    trend = df.groupby("year", as_index=False)[STATUS_ORDER + ["reported_outcomes"]].sum().sort_values("year")
    years = trend["year"].astype(int).tolist()

    handles = [
        Patch(facecolor=STATUS_COLORS[s], edgecolor="none", label=STATUS_LABELS[s])
        for s in STATUS_ORDER
    ]
    fig, ax = create_canvas(
        figsize=(13.5, 7.8),
        title="Xu hướng các trạng thái đo lường Spoofer theo năm",
        subtitle="Tổng hợp trên cả bốn trường phép thử IPv4 và IPv6 (privatespoof, routedspoof, privatespoof6, routedspoof6)",
        source_caption=source_caption,
        legend_handles=handles,
        rect=(0.075, 0.125, 0.96, 0.78),
    )

    max_val = nice_max(float(trend[STATUS_ORDER].to_numpy().max()))
    ax.set_ylim(0, max_val * 1.08)
    ax.set_xticks(years)
    ax.set_xticklabels([str(y) for y in years], fontsize=11, fontweight="bold")
    ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(5))
    ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: fmt_k(v)))
    ax.grid(axis="y", color=GRID_COLOR, linewidth=0.9)
    ax.grid(axis="x", color="#f1f5f9", linewidth=0.8)

    for status in STATUS_ORDER:
        vals = trend[status].astype(float).tolist()
        ax.plot(
            years,
            vals,
            color=STATUS_COLORS[status],
            linewidth=2.8,
            marker="o",
            markersize=7.8,
            markerfacecolor="#ffffff",
            markeredgewidth=2.5,
            zorder=4,
        )
        for i, (yr, val) in enumerate(zip(years, vals)):
            if status == "blocked" or i == 0 or i == len(years) - 1:
                ax.text(
                    yr,
                    val + max_val * 0.025,
                    fmt_k(val),
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                    fontweight="bold",
                    color=STATUS_COLORS[status],
                )

    save(fig, "02_all_status_trends.png")


def plot_03_blocked_pct(yearly: pd.DataFrame, source_caption: str) -> None:
    df = ensure_wide(yearly, ["year", "ip_version", "test_type" if "test_type" in yearly.columns else "test_scope"])
    if "ip_version" not in df.columns and "test_field" in df.columns:
        df["ip_version"] = df["test_field"].astype(str).str.endswith("6").map({True: "IPv6", False: "IPv4"})

    tot = df.groupby("year", as_index=False)[["blocked", "reported_outcomes"]].sum().sort_values("year")
    tot["pct"] = 100.0 * tot["blocked"] / tot["reported_outcomes"].replace(0, pd.NA)
    years = tot["year"].astype(int).tolist()

    series = [
        ("Tổng (IPv4 + IPv6)", ACCENT_TEAL, "-", 3.0, tot["pct"].astype(float).tolist(), 12),
    ]

    if "ip_version" in df.columns:
        for ip_ver, color, ls, dy in [
            ("IPv4", IPV4_LINE, "--", -17),
            ("IPv6", IPV6_LINE, ":", 12),
        ]:
            sub = (
                df[df["ip_version"] == ip_ver]
                .groupby("year", as_index=False)[["blocked", "reported_outcomes"]]
                .sum()
                .set_index("year")
                .reindex(years)
                .fillna(0)
            )
            pcts = (100.0 * sub["blocked"] / sub["reported_outcomes"].replace(0, pd.NA)).astype(float).tolist()
            series.append((f"Chỉ {ip_ver}", color, ls, 2.3, pcts, dy))

    handles = [Patch(facecolor=c, edgecolor="none", label=lbl) for lbl, c, *_ in series]
    fig, ax = create_canvas(
        figsize=(13.5, 7.8),
        title="Tỷ lệ kết quả Blocked trên tổng kết quả hợp lệ theo năm (%)",
        subtitle="Mẫu số gồm đủ 4 trạng thái (blocked, rewritten, received, unknown) — lưu ý mẫu IPv6 nhỏ hơn nhiều so với IPv4",
        source_caption=source_caption,
        legend_handles=handles,
        rect=(0.075, 0.125, 0.96, 0.78),
    )

    ax.set_ylim(0, 102)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels([f"{p}%" for p in [0, 20, 40, 60, 80, 100]], fontsize=10.5)
    ax.set_xticks(years)
    ax.set_xticklabels([str(y) for y in years], fontsize=11, fontweight="bold")
    ax.grid(axis="y", color=GRID_COLOR, linewidth=0.9)
    ax.grid(axis="x", color="#f1f5f9", linewidth=0.8)

    for lbl, color, ls, lw, vals, dy in series:
        ax.plot(
            years,
            vals,
            color=color,
            linestyle=ls,
            linewidth=lw,
            marker="o",
            markersize=7.6 if lbl.startswith("Tổng") else 6.6,
            markerfacecolor="#ffffff",
            markeredgewidth=2.4,
            zorder=4,
        )
        for yr, val in zip(years, vals):
            if pd.isna(val):
                continue
            ax.annotate(
                f"{val:.1f}%",
                xy=(yr, val),
                xytext=(0, dy),
                textcoords="offset points",
                ha="center",
                va="center",
                fontsize=8.6,
                fontweight="bold",
                color=color,
            )

    save(fig, "03_blocked_trend_by_year.png")


def plot_04_top_countries(country: pd.DataFrame, source_caption: str) -> None:
    df = ensure_wide(country, ["country", "ip_version", "test_type" if "test_type" in country.columns else "test_scope"])
    df["country"] = df["country"].astype(str).str.upper()
    top = (
        df.groupby("country", as_index=False)[STATUS_ORDER + ["reported_outcomes"]]
        .sum()
        .sort_values("reported_outcomes", ascending=False)
        .head(15)
        .iloc[::-1]
        .reset_index(drop=True)
    )

    handles = [
        Patch(facecolor=STATUS_COLORS[s], edgecolor="none", label=STATUS_LABELS[s])
        for s in STATUS_ORDER
    ]
    fig, ax = create_canvas(
        figsize=(13.5, 8.6),
        title="15 quốc gia có số lượng kết quả đo lường cao nhất",
        subtitle="Phân bố xếp chồng theo 4 trạng thái — dữ liệu cộng đồng không đại diện toàn bộ hạ tầng mạng mỗi quốc gia",
        source_caption=source_caption,
        legend_handles=handles,
        rect=(0.08, 0.11, 0.92, 0.795),
    )

    max_val = nice_max(float(top["reported_outcomes"].max()) * 1.15)
    ax.set_xlim(0, max_val)
    ax.xaxis.set_major_locator(mpl.ticker.MaxNLocator(5))
    ax.xaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: fmt_k(v)))
    ax.grid(axis="x", color=GRID_COLOR, linewidth=0.9)
    ax.spines["bottom"].set_visible(False)

    ys = list(range(len(top)))
    left = [0.0] * len(top)
    for status in STATUS_ORDER:
        vals = top[status].astype(float).tolist()
        ax.barh(
            ys,
            vals,
            left=left,
            height=0.66,
            color=STATUS_COLORS[status],
            edgecolor="none",
            zorder=3,
        )
        left = [l + v for l, v in zip(left, vals)]

    ax.set_yticks(ys)
    ax.set_yticklabels(top["country"].tolist(), fontsize=10.5, fontweight="bold")

    for i, row in top.iterrows():
        total = float(row["reported_outcomes"])
        pct = (100.0 * float(row["blocked"]) / total) if total else 0.0
        ax.text(
            total + max_val * 0.012,
            i,
            f"{fmt_k(total)} ({pct:.1f}% blocked)",
            va="center",
            ha="left",
            fontsize=8.8,
            fontweight="bold",
            color=TEXT_BODY,
        )

    save(fig, "04_top_countries_blocked.png")


def plot_05_coverage(coverage: pd.DataFrame, source_caption: str) -> None:
    """Hỗ trợ cả định dạng coverage_pct (IPv4 vs IPv6 %) lẫn định dạng unique_sessions."""
    if {"coverage_pct", "ip_version", "year"}.issubset(coverage.columns):
        df = coverage.copy()
        if "test_type" in df.columns:
            df = df[df["test_type"] == "private"].copy()
        elif "test_scope" in df.columns:
            df = df[df["test_scope"] == "private"].copy()

        piv = df.pivot_table(index="year", columns="ip_version", values="coverage_pct", aggfunc="first").sort_index()
        sess = df.groupby("year")["total_sessions"].max() if "total_sessions" in df.columns else None
        years = piv.index.astype(int).tolist()
        v4 = piv.get("IPv4", pd.Series([0] * len(years), index=piv.index)).fillna(0).astype(float).tolist()
        v6 = piv.get("IPv6", pd.Series([0] * len(years), index=piv.index)).fillna(0).astype(float).tolist()

        handles = [
            Patch(facecolor=IPV4_BAR, edgecolor="none", label="Độ bao phủ IPv4 (%)"),
            Patch(facecolor=IPV6_BAR, edgecolor="none", label="Độ bao phủ IPv6 (%)"),
        ]
        fig, ax = create_canvas(
            figsize=(13.5, 7.8),
            title="Độ bao phủ dữ liệu đo lường theo năm: IPv4 so với IPv6 (%)",
            subtitle="Tỷ lệ phần trăm phiên đo có kết quả hợp lệ (không bị thiếu) cho từng họ địa chỉ IP",
            source_caption=source_caption,
            legend_handles=handles,
            rect=(0.075, 0.145, 0.96, 0.78),
        )

        ax.set_ylim(0, 108)
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.set_yticklabels([f"{p}%" for p in [0, 20, 40, 60, 80, 100]], fontsize=10.5)
        ax.grid(axis="y", color=GRID_COLOR, linewidth=0.9)

        xs = list(range(len(years)))
        w = 0.34
        gap = 0.04
        b4 = ax.bar([x - (w + gap) / 2 for x in xs], v4, width=w, color=IPV4_BAR, zorder=3)
        b6 = ax.bar([x + (w + gap) / 2 for x in xs], v6, width=w, color=IPV6_BAR, zorder=3)

        for bar, val in zip(b4, v4):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 1.5, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=IPV4_BAR)
        for bar, val in zip(b6, v6):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 1.5, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=IPV6_BAR)

        ax.set_xticks(xs)
        ax.set_xticklabels([str(y) for y in years], fontsize=11, fontweight="bold")
        if sess is not None:
            for idx, yr in enumerate(years):
                ax.text(idx, -9.5, f"{fmt_k(float(sess.loc[yr]))} phiên", ha="center", va="top", fontsize=8.8, color=TEXT_MUTED)

        save(fig, "05_data_coverage_by_year.png")
        return

    # Fallback khi bảng yearly_data_coverage.csv được tạo mới trực tiếp bởi 03_data_analysis.py
    if {"year", "test_field", "unique_sessions"}.issubset(coverage.columns):
        df = coverage.copy()
        df["ip_version"] = df["test_field"].astype(str).str.endswith("6").map({True: "IPv6", False: "IPv4"})
        sub = df[df["test_field"].isin(["privatespoof", "privatespoof6"])]
        if sub.empty:
            sub = df
        piv = sub.pivot_table(index="year", columns="ip_version", values="unique_sessions", aggfunc="max").sort_index()
        years = piv.index.astype(int).tolist()
        v4 = piv.get("IPv4", pd.Series([0] * len(years), index=piv.index)).fillna(0).astype(float).tolist()
        v6 = piv.get("IPv6", pd.Series([0] * len(years), index=piv.index)).fillna(0).astype(float).tolist()

        handles = [
            Patch(facecolor=IPV4_BAR, edgecolor="none", label="Số phiên có kết quả IPv4"),
            Patch(facecolor=IPV6_BAR, edgecolor="none", label="Số phiên có kết quả IPv6"),
        ]
        fig, ax = create_canvas(
            figsize=(13.5, 7.8),
            title="Số lượng phiên đo hợp lệ theo năm: IPv4 so với IPv6",
            subtitle="Số phiên đo duy nhất có kết quả không thiếu cho từng họ địa chỉ IP",
            source_caption=source_caption,
            legend_handles=handles,
            rect=(0.075, 0.13, 0.96, 0.78),
        )
        max_val = nice_max(max(max(v4, default=0), max(v6, default=0)))
        ax.set_ylim(0, max_val * 1.1)
        ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(5))
        ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: fmt_k(v)))
        ax.grid(axis="y", color=GRID_COLOR, linewidth=0.9)

        xs = list(range(len(years)))
        w = 0.34
        gap = 0.04
        b4 = ax.bar([x - (w + gap) / 2 for x in xs], v4, width=w, color=IPV4_BAR, zorder=3)
        b6 = ax.bar([x + (w + gap) / 2 for x in xs], v6, width=w, color=IPV6_BAR, zorder=3)
        for bar, val in zip(b4, v4):
            ax.text(bar.get_x() + bar.get_width() / 2, val + max_val * 0.015, fmt_k(val), ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=IPV4_BAR)
        for bar, val in zip(b6, v6):
            ax.text(bar.get_x() + bar.get_width() / 2, val + max_val * 0.015, fmt_k(val), ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=IPV6_BAR)
        ax.set_xticks(xs)
        ax.set_xticklabels([str(y) for y in years], fontsize=11, fontweight="bold")
        save(fig, "05_data_coverage_by_year.png")


def main() -> None:
    configure_style()
    FIGURES.mkdir(parents=True, exist_ok=True)
    source_caption = get_source_caption()

    overall_path = TABLES / "overall_status_summary.csv"
    yearly_path = TABLES / "yearly_status_summary.csv"
    country_path = TABLES / "country_status_summary.csv"
    coverage_path = TABLES / "yearly_data_coverage.csv"

    if not overall_path.exists():
        raise SystemExit("Không tìm thấy bảng tổng hợp. Hãy chạy 03_data_analysis.py trước.")

    overall = pd.read_csv(overall_path)
    plot_01_overall(overall, source_caption)

    if yearly_path.exists():
        yearly = pd.read_csv(yearly_path)
        if "year" in yearly.columns:
            plot_02_yearly_trends(yearly, source_caption)
            plot_03_blocked_pct(yearly, source_caption)

    if country_path.exists():
        country = pd.read_csv(country_path)
        plot_04_top_countries(country, source_caption)

    if coverage_path.exists():
        coverage = pd.read_csv(coverage_path)
        plot_05_coverage(coverage, source_caption)

    print(f"Hoàn tất! Tất cả biểu đồ PNG đã lưu trong: {FIGURES}")


if __name__ == "__main__":
    main()
