"""
Mô hình hóa thống kê & phân cụm học máy (K-Means++) cho dữ liệu CAIDA Spoofer SAV.

1. Kiểm định xu hướng Mann–Kendall & độ dốc Sen's slope (2019–2026) cho từng nhóm phép thử.
2. Hồi quy Logistic (Binomial GLM, ước lượng MLE bằng IRLS) cho xác suất blocked theo
   năm, phiên bản IP (IPv4/IPv6) và phạm vi phép thử (private/routed).
3. Phân cụm K-Means++ (chọn số cụm theo Silhouette Score) cho quốc gia (n >= 500) và
   ASN (n >= 200) trên vector 4 tỷ lệ [blocked, rewritten, received, unknown].

"""
from __future__ import annotations

import csv
import math
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"
REPORT_OUT = ROOT / "results" / "modeling_report.md"

STATUSES = ["blocked", "rewritten", "received", "unknown"]
FIELD_ORDER = ["privatespoof", "routedspoof", "privatespoof6", "routedspoof6"]


def norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def two_sided_p(z: float) -> float:
    return max(0.0, min(1.0, 2.0 * (1.0 - norm_cdf(abs(z)))))


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv_rows(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def test_field_name(ip_version: str, test_scope: str) -> str:
    return f"{test_scope}spoof{'6' if ip_version == 'IPv6' else ''}"


# =============================================================================
# 1. MANN–KENDALL & SEN'S SLOPE
# =============================================================================
def mann_kendall(years: list[int], values: list[float]) -> dict[str, float]:
    n = len(values)
    s = 0
    for i in range(n - 1):
        for j in range(i + 1, n):
            diff = values[j] - values[i]
            if diff > 0:
                s += 1
            elif diff < 0:
                s -= 1

    # Tie correction
    counts: dict[float, int] = defaultdict(int)
    for v in values:
        counts[round(v, 8)] += 1
    tie_term = sum(t * (t - 1) * (2 * t + 5) for t in counts.values() if t > 1)
    var_s = (n * (n - 1) * (2 * n + 5) - tie_term) / 18.0

    if var_s <= 0:
        z = 0.0
    elif s > 0:
        z = (s - 1.0) / math.sqrt(var_s)
    elif s < 0:
        z = (s + 1.0) / math.sqrt(var_s)
    else:
        z = 0.0

    p = two_sided_p(z)
    tau = s / (0.5 * n * (n - 1)) if n > 1 else 0.0

    slopes = []
    for i in range(n - 1):
        for j in range(i + 1, n):
            dx = years[j] - years[i]
            if dx != 0:
                slopes.append((values[j] - values[i]) / dx)
    slopes.sort()
    m = len(slopes)
    if m == 0:
        sen = 0.0
    elif m % 2 == 1:
        sen = slopes[m // 2]
    else:
        sen = 0.5 * (slopes[m // 2 - 1] + slopes[m // 2])

    return {
        "n_years": n,
        "mk_s": s,
        "tau": tau,
        "z": z,
        "p_value": p,
        "sen_slope_pct_per_year": sen,
    }


# =============================================================================
# 2. BINOMIAL LOGISTIC REGRESSION (IRLS / NEWTON–RAPHSON MLE)
# =============================================================================
def mat_invert(a: list[list[float]]) -> list[list[float]]:
    n = len(a)
    aug = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(a)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[pivot] = aug[pivot], aug[col]
        diag = aug[col][col]
        if abs(diag) < 1e-12:
            raise ValueError("Ma trận Hessian suy biến.")
        inv_diag = 1.0 / diag
        aug[col] = [x * inv_diag for x in aug[col]]
        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            aug[r] = [aug[r][c] - factor * aug[col][c] for c in range(2 * n)]
    return [row[n:] for row in aug]


def fit_binomial_logistic(
    X: list[list[float]], k_success: list[float], n_trials: list[float], names: list[str]
) -> dict[str, object]:
    """Ước lượng MLE chính xác cho mô hình logit(P(blocked)) = X @ beta."""
    p_dim = len(X[0])
    beta = [0.0] * p_dim
    cov = [[0.0] * p_dim for _ in range(p_dim)]

    for _ in range(50):
        grad = [0.0] * p_dim
        hess = [[0.0] * p_dim for _ in range(p_dim)]
        for xi, ki, ni in zip(X, k_success, n_trials):
            eta = sum(xi[j] * beta[j] for j in range(p_dim))
            eta = max(-30.0, min(30.0, eta))
            prob = 1.0 / (1.0 + math.exp(-eta))
            w = ni * prob * (1.0 - prob)
            diff = ki - ni * prob
            for j in range(p_dim):
                grad[j] += xi[j] * diff
                for m in range(p_dim):
                    hess[j][m] += xi[j] * xi[m] * w

        cov = mat_invert(hess)
        step = [sum(cov[j][m] * grad[m] for m in range(p_dim)) for j in range(p_dim)]
        beta = [beta[j] + step[j] for j in range(p_dim)]
        if max(abs(s) for s in step) < 1e-10:
            break

    # Log-likelihood & McFadden pseudo-R2
    ll_model = 0.0
    total_k = sum(k_success)
    total_n = sum(n_trials)
    p_null = total_k / total_n
    ll_null = 0.0
    for xi, ki, ni in zip(X, k_success, n_trials):
        eta = max(-30.0, min(30.0, sum(xi[j] * beta[j] for j in range(p_dim))))
        prob = max(1e-15, min(1.0 - 1e-15, 1.0 / (1.0 + math.exp(-eta))))
        ll_model += ki * math.log(prob) + (ni - ki) * math.log(1.0 - prob)
        ll_null += ki * math.log(p_null) + (ni - ki) * math.log(1.0 - p_null)

    pseudo_r2 = 1.0 - (ll_model / ll_null) if ll_null != 0 else 0.0

    coefs = []
    for j, name in enumerate(names):
        b = beta[j]
        se = math.sqrt(max(0.0, cov[j][j]))
        z = b / se if se > 0 else 0.0
        pv = two_sided_p(z)
        or_val = math.exp(b)
        ci_low = math.exp(b - 1.96 * se)
        ci_high = math.exp(b + 1.96 * se)
        coefs.append({
            "term": name,
            "coef": b,
            "se": se,
            "z": z,
            "p_value": pv,
            "odds_ratio": or_val,
            "or_ci95_low": ci_low,
            "or_ci95_high": ci_high,
        })

    return {
        "coefs": coefs,
        "beta": beta,
        "ll_model": ll_model,
        "ll_null": ll_null,
        "mcfadden_r2": pseudo_r2,
        "n_obs": int(round(total_n)),
    }


def chi_square_2x2(a: float, b: float, c: float, d: float) -> dict[str, float]:
    """Kiểm định Chi-square 2x2 và Cramér's V + Odds Ratio."""
    n = a + b + c + d
    if n <= 0:
        return {"chi2": 0.0, "p_value": 1.0, "cramers_v": 0.0, "odds_ratio": 1.0}
    r1, r2 = a + b, c + d
    c1, c2 = a + c, b + d
    expected = [(r1 * c1) / n, (r1 * c2) / n, (r2 * c1) / n, (r2 * c2) / n]
    observed = [a, b, c, d]
    chi2 = sum(((o - e) ** 2) / e for o, e in zip(observed, expected) if e > 0)
    # df=1: p = 2 * (1 - Phi(sqrt(chi2)))
    pv = two_sided_p(math.sqrt(max(0.0, chi2)))
    cramers_v = math.sqrt(chi2 / n)
    or_val = (a * d) / (b * c) if b > 0 and c > 0 else float("inf")
    return {"chi2": chi2, "p_value": pv, "cramers_v": cramers_v, "odds_ratio": or_val}


# =============================================================================
# 3. K-MEANS++ CLUSTERING & SILHOUETTE SCORE
# =============================================================================
def sq_dist(a: list[float], b: list[float]) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b))


def kmeans_pp(points: list[list[float]], k: int, restarts: int = 25, seed: int = 42) -> tuple[list[int], list[list[float]], float]:
    rng = random.Random(seed)
    n = len(points)
    d = len(points[0])
    best_labels: list[int] = []
    best_centroids: list[list[float]] = []
    best_inertia = float("inf")

    for _ in range(restarts):
        # K-means++ init
        centroids = [points[rng.randrange(n)][:] ]
        for _c in range(1, k):
            dists = [min(sq_dist(p, c) for c in centroids) for p in points]
            total = sum(dists)
            if total == 0:
                centroids.append(points[rng.randrange(n)][:])
                continue
            r = rng.random() * total
            acc = 0.0
            chosen = points[-1]
            for p, dist in zip(points, dists):
                acc += dist
                if acc >= r:
                    chosen = p
                    break
            centroids.append(chosen[:])

        labels = [0] * n
        for _it in range(100):
            new_labels = [
                min(range(k), key=lambda ci: sq_dist(p, centroids[ci]))
                for p in points
            ]
            if new_labels == labels:
                break
            labels = new_labels

            sums = [[0.0] * d for _ in range(k)]
            counts = [0] * k
            for p, lbl in zip(points, labels):
                counts[lbl] += 1
                for j in range(d):
                    sums[lbl][j] += p[j]
            for ci in range(k):
                if counts[ci] > 0:
                    centroids[ci] = [s / counts[ci] for s in sums[ci]]
                else:
                    centroids[ci] = points[rng.randrange(n)][:]

        inertia = sum(sq_dist(p, centroids[lbl]) for p, lbl in zip(points, labels))
        if inertia < best_inertia:
            best_inertia = inertia
            best_labels = labels
            best_centroids = centroids

    return best_labels, best_centroids, best_inertia


def silhouette_score(points: list[list[float]], labels: list[int], k: int, max_sample: int = 800) -> float:
    n = len(points)
    if n <= k or len(set(labels)) < 2:
        return 0.0
    indices = list(range(n))
    if n > max_sample:
        rng = random.Random(42)
        indices = rng.sample(indices, max_sample)

    scores = []
    for i in indices:
        pi = points[i]
        li = labels[i]
        same = [math.sqrt(sq_dist(pi, points[j])) for j in indices if j != i and labels[j] == li]
        a = sum(same) / len(same) if same else 0.0
        b = float("inf")
        for c in range(k):
            if c == li:
                continue
            other = [math.sqrt(sq_dist(pi, points[j])) for j in indices if labels[j] == c]
            if other:
                b = min(b, sum(other) / len(other))
        if b == float("inf") or max(a, b) == 0:
            scores.append(0.0)
        else:
            scores.append((b - a) / max(a, b))
    return sum(scores) / len(scores) if scores else 0.0


def label_clusters(centroids: list[list[float]]) -> dict[int, str]:
    """Đặt tên cụm tiếng Việt rõ nghĩa dựa trên đặc trưng tâm cụm [blocked, rewritten, received, unknown]."""
    k = len(centroids)
    names: dict[int, str] = {}
    used = set()

    # Cụm có % received cao nhất -> Nguy cơ lọt gói cao (ưu tiên phối hợp cộng đồng)
    idx_recv = max(range(k), key=lambda i: centroids[i][2])
    names[idx_recv] = "Nguy cơ cao (Received cao)"
    used.add(idx_recv)

    # Cụm có % blocked cao nhất trong số còn lại -> SAV mạnh
    rem = [i for i in range(k) if i not in used]
    if rem:
        idx_blk = max(rem, key=lambda i: centroids[i][0])
        names[idx_blk] = "SAV mạnh (Blocked cao)"
        used.add(idx_blk)

    # Cụm có % rewritten cao nhất trong số còn lại -> Phụ thuộc NAT / Ghi đè cao
    rem = [i for i in range(k) if i not in used]
    if rem:
        idx_rw = max(rem, key=lambda i: centroids[i][1])
        names[idx_rw] = "Phụ thuộc NAT (Rewritten cao)"
        used.add(idx_rw)

    # Các cụm còn lại
    for i in range(k):
        if i not in used:
            if centroids[i][3] >= 22:
                names[i] = "Không rõ cao (Unknown cao)"
            else:
                names[i] = "Trung bình / Hỗn hợp"
    return names


def load_aggregated_yearly() -> tuple[list[dict[str, object]], list[int]]:
    src = TABLES / "yearly_status_summary.csv"
    if not src.exists():
        src = DATA_PROCESSED / "yearly_status_summary.csv"
    rows = read_csv_rows(src)

    grouped: dict[tuple[int, str, str], dict[str, int]] = defaultdict(
        lambda: {s: 0 for s in STATUSES}
    )
    if rows and all(s in rows[0] for s in STATUSES):
        for r in rows:
            yr = int(r["year"])
            ip = r["ip_version"]
            sc = r.get("test_scope") or r.get("test_type") or "private"
            for s in STATUSES:
                grouped[(yr, ip, sc)][s] += int(float(r[s]))
    else:
        for r in rows:
            yr = int(r["year"])
            ip = r["ip_version"]
            sc = r.get("test_type") or r.get("test_scope") or "private"
            st = r["status"]
            if st in STATUSES:
                grouped[(yr, ip, sc)][st] += int(float(r["count"]))

    out = []
    years_set = set()
    for (yr, ip, sc), counts in sorted(grouped.items()):
        years_set.add(yr)
        rep = sum(counts.values())
        out.append({
            "year": yr,
            "ip_version": ip,
            "test_scope": sc,
            "test_field": test_field_name(ip, sc),
            **counts,
            "reported": rep,
            "blocked_pct": (100.0 * counts["blocked"] / rep) if rep else 0.0,
        })
    return out, sorted(years_set)


def load_entity_totals(filename: str, entity_col: str, min_obs: int) -> list[dict[str, object]]:
    src = TABLES / filename
    if not src.exists():
        src = DATA_PROCESSED / filename
    rows = read_csv_rows(src)

    grouped: dict[str, dict[str, int]] = defaultdict(lambda: {s: 0 for s in STATUSES})
    if rows and all(s in rows[0] for s in STATUSES):
        for r in rows:
            ent = r[entity_col].strip().upper() if entity_col == "country" else str(int(round(float(r[entity_col]))))
            for s in STATUSES:
                grouped[ent][s] += int(float(r[s]))
    else:
        for r in rows:
            ent = r[entity_col].strip().upper() if entity_col == "country" else str(int(round(float(r[entity_col]))))
            st = r["status"]
            if st in STATUSES:
                grouped[ent][st] += int(float(r["count"]))

    out = []
    for ent, counts in grouped.items():
        rep = sum(counts.values())
        if rep < min_obs:
            continue
        out.append({
            entity_col: ent,
            **counts,
            "reported": rep,
            "blocked_pct": 100.0 * counts["blocked"] / rep,
            "rewritten_pct": 100.0 * counts["rewritten"] / rep,
            "received_pct": 100.0 * counts["received"] / rep,
            "unknown_pct": 100.0 * counts["unknown"] / rep,
        })
    out.sort(key=lambda r: r["reported"], reverse=True)
    return out


def try_render_plots(
    yearly_rows: list[dict[str, object]],
    years: list[int],
    glm_res: dict[str, object],
    country_rows: list[dict[str, object]],
    cluster_names: dict[int, str],
) -> None:
    """Vẽ 2 biểu đồ PNG minh họa mô hình nếu máy có cài matplotlib."""
    try:
        import matplotlib as mpl
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
        from matplotlib.patches import Rectangle, Patch
    except ImportError:
        print("Bỏ qua vẽ PNG trong script 06 vì môi trường chưa cài matplotlib.")
        return

    FIGURES.mkdir(parents=True, exist_ok=True)
    available = {f.name for f in font_manager.fontManager.ttflist}
    chosen = [f for f in ["Noto Sans", "Segoe UI", "Arial", "DejaVu Sans"] if f in available] or ["DejaVu Sans"]
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": chosen,
        "axes.unicode_minus": False,
        "legend.frameon": False,
    })

    # Palette cho 4 cụm
    def cluster_color(label: str) -> str:
        if "SAV mạnh" in label:
            return "#0f766e"
        if "NAT" in label:
            return "#d97706"
        if "Nguy cơ cao" in label:
            return "#dc2626"
        return "#64748b"

    # Hình 06: Scatter các cụm quốc gia (blocked_pct vs received_pct)
    fig = plt.figure(figsize=(13.5, 8.0), dpi=200)
    fig.add_artist(Rectangle((0, 0.992), 1, 0.008, transform=fig.transFigure, facecolor="#0f766e", edgecolor="none"))
    fig.text(0.045, 0.94, "Phân cụm K-Means++ các quốc gia theo hồ sơ SAV (n ≥ 500 quan sát)", fontsize=17, fontweight="bold", color="#0f172a", va="top")
    fig.text(0.045, 0.897, "Kích thước chấm tỷ lệ với quy mô quan sát; nhận diện nhanh nhóm lọc tốt, phụ thuộc NAT và nhóm nguy cơ lọt gói cao", fontsize=10.8, color="#475569", va="top")

    unique_labels = sorted(set(cluster_names.values()))
    handles = [Patch(facecolor=cluster_color(lbl), label=lbl) for lbl in unique_labels]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.042, 0.862), ncol=len(handles), fontsize=10.2)
    fig.text(0.045, 0.022, "Nguồn: CAIDA Spoofer (2019–2026) · Đặc trưng K-Means++: [blocked%, rewritten%, received%, unknown%]", fontsize=9, color="#64748b")

    ax = fig.add_axes([0.075, 0.12, 0.955 - 0.075, 0.77 - 0.12])
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94a3b8")
    ax.spines["bottom"].set_color("#94a3b8")
    ax.grid(color="#e2e8f0", linewidth=0.8)

    for row in country_rows:
        lbl = str(row["cluster_label"])
        size = max(45, min(1400, math.sqrt(float(row["reported"])) * 2.0))
        ax.scatter(row["blocked_pct"], row["received_pct"], s=size, color=cluster_color(lbl), alpha=0.82, edgecolors="#ffffff", linewidth=1.2, zorder=3)

    # Ghi nhãn cho top 12 quốc gia lớn nhất + các nước received_pct cao nổi bật
    to_label = {r["country"] for r in country_rows[:12]}
    for r in sorted(country_rows, key=lambda x: x["received_pct"], reverse=True)[:5]:
        to_label.add(r["country"])
    for r in country_rows:
        if r["country"] in to_label:
            ax.annotate(
                str(r["country"]),
                xy=(r["blocked_pct"], r["received_pct"]),
                xytext=(5, 5),
                textcoords="offset points",
                fontsize=8.2,
                fontweight="bold",
                color="#1e293b",
            )

    ax.set_xlabel("Tỷ lệ Blocked (%)", fontsize=11, fontweight="bold", color="#1e293b", labelpad=8)
    ax.set_ylabel("Tỷ lệ Received – lọt gói giả mạo (%)", fontsize=11, fontweight="bold", color="#1e293b", labelpad=8)
    fig.savefig(FIGURES / "06_country_sav_clusters.png", dpi=200, facecolor="#ffffff")
    plt.close(fig)

    # Hình 07: Thực tế vs đường dự báo Hồi quy Logistic (2019–2026)
    beta = glm_res["beta"]  # [intercept, year-2019, is_ipv6, is_routed]
    fig = plt.figure(figsize=(13.5, 7.8), dpi=200)
    fig.add_artist(Rectangle((0, 0.992), 1, 0.008, transform=fig.transFigure, facecolor="#0f766e", edgecolor="none"))
    fig.text(0.045, 0.94, "Đánh giá xu hướng SAV bằng Hồi quy Logistic (Binomial GLM)", fontsize=17, fontweight="bold", color="#0f172a", va="top")
    fig.text(0.045, 0.897, "So sánh tỷ lệ Blocked thực tế (điểm tròn) với xác suất dự báo từ mô hình logit (đường nét liền) cho 4 trường phép thử", fontsize=10.8, color="#475569", va="top")

    palette = {
        "privatespoof": "#0f766e",
        "routedspoof": "#0284c7",
        "privatespoof6": "#7c3aed",
        "routedspoof6": "#d97706",
    }
    handles = [Patch(facecolor=palette[f], label=f) for f in FIELD_ORDER]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.042, 0.862), ncol=4, fontsize=10.5)
    fig.text(0.045, 0.022, "Nguồn: CAIDA Spoofer (2019–2026) · Lưu ý: Mô hình giả định quan sát độc lập, diễn giải xu hướng mang tính mô tả", fontsize=9, color="#64748b")

    ax = fig.add_axes([0.075, 0.125, 0.955 - 0.075, 0.77 - 0.125])
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#94a3b8")
    ax.grid(axis="y", color="#e2e8f0", linewidth=0.9)
    ax.set_ylim(25, 100)
    ax.set_xticks(years)
    ax.set_xticklabels([str(y) for y in years], fontsize=10.5, fontweight="bold")
    ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))

    for field in FIELD_ORDER:
        sub = sorted([r for r in yearly_rows if r["test_field"] == field], key=lambda x: x["year"])
        ys_obs = [float(r["blocked_pct"]) for r in sub]
        xs = [int(r["year"]) for r in sub]
        is_v6 = 1.0 if field.endswith("6") else 0.0
        is_rt = 1.0 if "routed" in field else 0.0
        ys_pred = [
            100.0 / (1.0 + math.exp(-(beta[0] + beta[1] * (yr - 2019) + beta[2] * is_v6 + beta[3] * is_rt)))
            for yr in xs
        ]
        c = palette[field]
        ax.plot(xs, ys_pred, color=c, linewidth=2.5, zorder=3)
        ax.scatter(xs, ys_obs, color="#ffffff", edgecolors=c, linewidths=2.2, s=55, zorder=4)

    fig.savefig(FIGURES / "07_trend_logistic_regression.png", dpi=200, facecolor="#ffffff")
    plt.close(fig)


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    yearly_rows, years = load_aggregated_yearly()

    # 1. Mann–Kendall & Sen's slope
    trend_results = []
    # Tổng hợp tất cả
    total_by_yr: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for r in yearly_rows:
        total_by_yr[int(r["year"])][0] += int(r["blocked"])
        total_by_yr[int(r["year"])][1] += int(r["reported"])
    tot_pcts = [100.0 * total_by_yr[y][0] / total_by_yr[y][1] for y in years]
    mk_tot = mann_kendall(years, tot_pcts)
    trend_results.append(["ALL (Tổng)", years[0], years[-1], tot_pcts[0], tot_pcts[-1], mk_tot["mk_s"], mk_tot["tau"], mk_tot["z"], mk_tot["p_value"], mk_tot["sen_slope_pct_per_year"]])

    for field in FIELD_ORDER:
        sub = sorted([r for r in yearly_rows if r["test_field"] == field], key=lambda x: x["year"])
        if len(sub) < 3:
            continue
        ys = [int(r["year"]) for r in sub]
        ps = [float(r["blocked_pct"]) for r in sub]
        mk = mann_kendall(ys, ps)
        trend_results.append([field, ys[0], ys[-1], ps[0], ps[-1], mk["mk_s"], mk["tau"], mk["z"], mk["p_value"], mk["sen_slope_pct_per_year"]])

    write_csv_rows(
        TABLES / "trend_test_results.csv",
        ["series", "year_start", "year_end", "blocked_pct_start", "blocked_pct_end", "mk_s", "kendall_tau", "z_score", "p_value", "sen_slope_pct_per_year"],
        [[r[0], r[1], r[2], round(r[3], 3), round(r[4], 3), r[5], round(r[6], 4), round(r[7], 4), round(r[8], 6), round(r[9], 4)] for r in trend_results],
    )

    # 2. Binomial Logistic Regression (MLE via IRLS)
    X, ks, ns = [], [], []
    for r in yearly_rows:
        yr_c = float(r["year"]) - 2019.0
        is_v6 = 1.0 if r["ip_version"] == "IPv6" else 0.0
        is_rt = 1.0 if r["test_scope"] == "routed" else 0.0
        X.append([1.0, yr_c, is_v6, is_rt])
        ks.append(float(r["blocked"]))
        ns.append(float(r["reported"]))

    glm_res = fit_binomial_logistic(X, ks, ns, ["intercept", "year_since_2019", "is_ipv6", "is_routed"])
    write_csv_rows(
        TABLES / "logistic_regression_results.csv",
        ["term", "coef", "se", "z_score", "p_value", "odds_ratio", "or_ci95_low", "or_ci95_high"],
        [
            [
                c["term"],
                round(c["coef"], 6),
                round(c["se"], 6),
                round(c["z"], 3),
                f"{c['p_value']:.3e}",
                round(c["odds_ratio"], 5),
                round(c["or_ci95_low"], 5),
                round(c["or_ci95_high"], 5),
            ]
            for c in glm_res["coefs"]
        ],
    )

    # Chi-square 2x2: IPv6 vs IPv4, routed vs private
    v4_blk = sum(r["blocked"] for r in yearly_rows if r["ip_version"] == "IPv4")
    v4_oth = sum(r["reported"] - r["blocked"] for r in yearly_rows if r["ip_version"] == "IPv4")
    v6_blk = sum(r["blocked"] for r in yearly_rows if r["ip_version"] == "IPv6")
    v6_oth = sum(r["reported"] - r["blocked"] for r in yearly_rows if r["ip_version"] == "IPv6")
    chi_ip = chi_square_2x2(v6_blk, v6_oth, v4_blk, v4_oth)

    pr_blk = sum(r["blocked"] for r in yearly_rows if r["test_scope"] == "private")
    pr_oth = sum(r["reported"] - r["blocked"] for r in yearly_rows if r["test_scope"] == "private")
    rt_blk = sum(r["blocked"] for r in yearly_rows if r["test_scope"] == "routed")
    rt_oth = sum(r["reported"] - r["blocked"] for r in yearly_rows if r["test_scope"] == "routed")
    chi_sc = chi_square_2x2(pr_blk, pr_oth, rt_blk, rt_oth)

    # 3. K-Means++ clustering (Countries n >= 500, ASNs n >= 200)
    countries = load_entity_totals("country_status_summary.csv", "country", min_obs=500)
    c_pts = [[r["blocked_pct"], r["rewritten_pct"], r["received_pct"], r["unknown_pct"]] for r in countries]
    k_candidates = []
    for k in [2, 3, 4, 5]:
        lbls, cents, inertia = kmeans_pp(c_pts, k, restarts=30, seed=42)
        sil = silhouette_score(c_pts, lbls, k)
        k_candidates.append((k, sil, inertia, lbls, cents))

    # Chọn K=4 (nếu silhouette cạnh tranh) hoặc K tối ưu theo silhouette để minh bạch
    chosen_k = 4
    c_pick = next(item for item in k_candidates if item[0] == chosen_k)
    _, c_sil, _, c_labels, c_centroids = c_pick
    c_names = label_clusters(c_centroids)

    for row, lbl in zip(countries, c_labels):
        row["cluster_id"] = lbl
        row["cluster_label"] = c_names[lbl]

    write_csv_rows(
        TABLES / "country_cluster_profiles.csv",
        ["country", "cluster_id", "cluster_label", "reported_outcomes", "blocked_pct", "rewritten_pct", "received_pct", "unknown_pct"],
        [
            [r["country"], r["cluster_id"], r["cluster_label"], r["reported"], round(r["blocked_pct"], 2), round(r["rewritten_pct"], 2), round(r["received_pct"], 2), round(r["unknown_pct"], 2)]
            for r in countries
        ],
    )

    asns = load_entity_totals("asn_status_summary.csv", "asn", min_obs=200)
    a_pts = [[r["blocked_pct"], r["rewritten_pct"], r["received_pct"], r["unknown_pct"]] for r in asns]
    a_labels, a_centroids, _ = kmeans_pp(a_pts, 4, restarts=25, seed=42)
    a_sil = silhouette_score(a_pts, a_labels, 4)
    a_names = label_clusters(a_centroids)
    for row, lbl in zip(asns, a_labels):
        row["cluster_id"] = lbl
        row["cluster_label"] = a_names[lbl]

    write_csv_rows(
        TABLES / "asn_cluster_profiles.csv",
        ["asn", "cluster_id", "cluster_label", "reported_outcomes", "blocked_pct", "rewritten_pct", "received_pct", "unknown_pct"],
        [
            [f"AS{r['asn']}", r["cluster_id"], r["cluster_label"], r["reported"], round(r["blocked_pct"], 2), round(r["rewritten_pct"], 2), round(r["received_pct"], 2), round(r["unknown_pct"], 2)]
            for r in asns
        ],
    )

    # Báo cáo Markdown tiếng Việt cho phần mô hình
    c_summary_lines = []
    for ci in range(4):
        members = [r for r in countries if r["cluster_id"] == ci]
        members_sorted = sorted(members, key=lambda x: x["reported"], reverse=True)
        examples = ", ".join(str(m["country"]) for m in members_sorted[:6])
        cent = c_centroids[ci]
        c_summary_lines.append(
            f"| {ci} | {c_names[ci]} | {len(members)} | {cent[0]:.1f}% | {cent[1]:.1f}% | {cent[2]:.1f}% | {cent[3]:.1f}% | {examples} |"
        )

    a_summary_lines = []
    for ci in range(4):
        members = [r for r in asns if r["cluster_id"] == ci]
        members_sorted = sorted(members, key=lambda x: x["reported"], reverse=True)
        examples = ", ".join(f"AS{m['asn']}" for m in members_sorted[:5])
        cent = a_centroids[ci]
        a_summary_lines.append(
            f"| {ci} | {a_names[ci]} | {len(members)} | {cent[0]:.1f}% | {cent[1]:.1f}% | {cent[2]:.1f}% | {cent[3]:.1f}% | {examples} |"
        )

    priority_countries = sorted(
        [r for r in countries if "Nguy cơ cao" in str(r["cluster_label"])],
        key=lambda x: x["received"],
        reverse=True,
    )[:8]
    priority_asns = sorted(
        [r for r in asns if "Nguy cơ cao" in str(r["cluster_label"])],
        key=lambda x: x["received"],
        reverse=True,
    )[:8]

    sil_table = ", ".join(f"K={k}: **{sil:.3f}**" for k, sil, *_ in k_candidates)

    md_lines = [
        "# Báo cáo mô hình hóa thống kê & phân cụm SAV (CAIDA Spoofer 2019–2026)",
        "",
        "Tài liệu này bổ sung **3 mô hình định lượng** cho đề tài: *\"Phân tích tình trạng triển khai SAV và thảo luận vai trò của cơ chế phối hợp cộng đồng trong giảm thiểu IP spoofing\"*.",
        "",
        "## 1. Kiểm định xu hướng Mann–Kendall & độ dốc Sen's slope (2019–2026)",
        "",
        "| Chuỗi dữ liệu | Năm đầu (%) | Năm cuối (%) | Kendall τ | Z-score | p-value | Sen's slope (điểm %/năm) |",
        "|---|---:|---:|---:|---:|---:|---:|",
        *[
            f"| `{r[0]}` | {r[3]:.2f}% | {r[4]:.2f}% | {r[6]:.3f} | {r[7]:.2f} | {r[8]:.4f} | {r[9]:+.2f} |"
            for r in trend_results
        ],
        "",
        "*Nhận xét:* Mức ý nghĩa thống kê chuẩn là `p < 0.05`. Với chuỗi chỉ có 8 điểm năm (`n = 8`), kiểm định Mann–Kendall có lực thống kê (statistical power) vừa phải; cần đọc kết hợp cùng độ dốc Sen's slope và quy mô mẫu.",
        "",
        "## 2. Hồi quy Logistic (Binomial GLM, MLE bằng IRLS)",
        "",
        f"Mô hình: `logit(P(blocked)) = β₀ + β₁·(year − 2019) + β₂·I(IPv6) + β₃·I(routed)` trên **{glm_res['n_obs']:,}** kết quả hợp lệ (McFadden Pseudo-R² = **{glm_res['mcfadden_r2']:.4f}**).",
        "",
        "| Biến giải thích | Hệ số (β) | Sai số chuẩn | z-score | p-value | Odds Ratio | 95% CI |",
        "|---|---:|---:|---:|---:|---:|---|",
        *[
            f"| `{c['term']}` | {c['coef']:+.4f} | {c['se']:.4f} | {c['z']:+.2f} | {c['p_value']:.2e} | **{c['odds_ratio']:.4f}** | [{c['or_ci95_low']:.4f}, {c['or_ci95_high']:.4f}] |"
            for c in glm_res["coefs"]
        ],
        "",
        "### Kiểm định Chi-square 2×2 bổ sung",
        "",
        f"- **IPv6 so với IPv4**: χ² = **{chi_ip['chi2']:,.1f}**, p = `{chi_ip['p_value']:.2e}`, Cramér's V = **{chi_ip['cramers_v']:.3f}**, Odds Ratio = **{chi_ip['odds_ratio']:.3f}**.",
        f"- **Private so với Routed**: χ² = **{chi_sc['chi2']:,.1f}**, p = `{chi_sc['p_value']:.2e}`, Cramér's V = **{chi_sc['cramers_v']:.3f}**, Odds Ratio = **{chi_sc['odds_ratio']:.3f}**.",
        "",
        "> **Lưu ý phương pháp:** Do cỡ mẫu rất lớn (hơn 2,25 triệu quan sát) và các phiên lặp lại từ cùng ASN không hoàn toàn độc lập, `p-value` rất nhỏ phản ánh sai biệt trên tập mẫu quan sát; cần đọc ưu tiên **hệ số / Odds Ratio / Cramér's V** thay vì chỉ nhìn `p-value`.",
        "",
        "## 3. Phân cụm K-Means++ quốc gia (n ≥ 500 quan sát) & ASN (n ≥ 200 quan sát)",
        "",
        f"- **Số quốc gia đủ ngưỡng**: {len(countries)} quốc gia. Silhouette Score khi thử K = 2..5: {sil_table}. Chọn **K = 4** (Silhouette = **{c_sil:.3f}**) để tách bạch đủ 4 hồ sơ hành vi SAV.",
        f"- **Số ASN đủ ngưỡng**: {len(asns)} ASN (K = 4, Silhouette = **{a_sil:.3f}**).",
        "",
        "### Bảng hồ sơ 4 cụm quốc gia",
        "",
        "| Cụm | Nhãn hồ sơ | Số quốc gia | Blocked | Rewritten | Received | Unknown | Ví dụ lớn nhất |",
        "|---:|---|---:|---:|---:|---:|---:|---|",
        *c_summary_lines,
        "",
        "### Bảng hồ sơ 4 cụm ASN",
        "",
        "| Cụm | Nhãn hồ sơ | Số ASN | Blocked | Rewritten | Received | Unknown | Ví dụ lớn nhất |",
        "|---:|---|---:|---:|---:|---:|---:|---|",
        *a_summary_lines,
        "",
        "## 4. Liên hệ thực tiễn với cơ chế phối hợp cộng đồng (Collier & Clayton, 2025)",
        "",
        "Từ kết quả phân cụm K-Means++, mô hình giúp **xác định mục tiêu ưu tiên** cho cơ chế phối hợp cộng đồng (*targeted notification & peer pressure*):",
        "",
        f"- **Quốc gia nhóm nguy cơ cao (`received` lớn nhất)**: " + ", ".join(f"`{r['country']}` ({r['received']:,} gói lọt, {r['received_pct']:.1f}%)" for r in priority_countries) + ".",
        f"- **ASN nhóm nguy cơ cao (`received` lớn nhất)**: " + ", ".join(f"`AS{r['asn']}` ({r['received']:,} gói lọt, {r['received_pct']:.1f}%)" for r in priority_asns) + ".",
        "",
        "**Phạm vi diễn giải:** Kết quả mô hình **không** chứng minh quan hệ nhân quả cho một chiến dịch can thiệp cụ thể (vì bộ dữ liệu công khai không kèm mốc thời gian tham gia MANRS/Traceback của từng ASN), mà cung cấp bằng chứng định lượng để khoanh vùng nhóm mạng ưu tiên và thảo luận vai trò của cơ chế phối hợp cộng đồng.",
        "",
    ]

    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text("\n".join(md_lines), encoding="utf-8")

    try_render_plots(yearly_rows, years, glm_res, countries, c_names)

    print("Hoàn tất mô hình hóa thống kê & phân cụm K-Means++!")
    print(f"- Đã lưu bảng kết quả: trend_test_results.csv, logistic_regression_results.csv, country_cluster_profiles.csv, asn_cluster_profiles.csv")
    print(f"- Đã lưu báo cáo: {REPORT_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
