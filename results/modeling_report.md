# Báo cáo mô hình hóa thống kê & phân cụm SAV (CAIDA Spoofer 2019–2026)

Tài liệu này bổ sung **3 mô hình định lượng** cho đề tài: *"Phân tích tình trạng triển khai SAV và thảo luận vai trò của cơ chế phối hợp cộng đồng trong giảm thiểu IP spoofing"*.

## 1. Kiểm định xu hướng Mann–Kendall & độ dốc Sen's slope (2019–2026)

| Chuỗi dữ liệu | Năm đầu (%) | Năm cuối (%) | Kendall τ | Z-score | p-value | Sen's slope (điểm %/năm) |
|---|---:|---:|---:|---:|---:|---:|
| `ALL (Tổng)` | 57.62% | 59.74% | 0.429 | 1.36 | 0.1735 | +0.26 |
| `privatespoof` | 52.91% | 58.28% | 0.429 | 1.36 | 0.1735 | +0.75 |
| `routedspoof` | 50.53% | 52.79% | 0.143 | 0.37 | 0.7105 | +0.06 |
| `privatespoof6` | 82.71% | 80.10% | -0.214 | -0.62 | 0.5362 | -0.45 |
| `routedspoof6` | 81.22% | 66.87% | -0.571 | -1.86 | 0.0635 | -1.16 |

*Nhận xét:* Mức ý nghĩa thống kê chuẩn là `p < 0.05`. Với chuỗi chỉ có 8 điểm năm (`n = 8`), kiểm định Mann–Kendall có lực thống kê (statistical power) vừa phải; cần đọc kết hợp cùng độ dốc Sen's slope và quy mô mẫu.

## 2. Hồi quy Logistic (Binomial GLM, MLE bằng IRLS)

Mô hình: `logit(P(blocked)) = β₀ + β₁·(year − 2019) + β₂·I(IPv6) + β₃·I(routed)` trên **2,255,500** kết quả hợp lệ (McFadden Pseudo-R² = **0.0382**).

| Biến giải thích | Hệ số (β) | Sai số chuẩn | z-score | p-value | Odds Ratio | 95% CI |
|---|---:|---:|---:|---:|---:|---|
| `intercept` | +0.1524 | 0.0028 | +53.79 | 0.00e+00 | **1.1646** | [1.1582, 1.1711] |
| `year_since_2019` | +0.0025 | 0.0006 | +4.32 | 1.56e-05 | **1.0025** | [1.0014, 1.0036] |
| `is_ipv6` | +1.1609 | 0.0036 | +318.56 | 0.00e+00 | **3.1929** | [3.1702, 3.2158] |
| `is_routed` | -0.1431 | 0.0028 | -51.68 | 0.00e+00 | **0.8667** | [0.8620, 0.8714] |

### Kiểm định Chi-square 2×2 bổ sung

- **IPv6 so với IPv4**: χ² = **108,090.6**, p = `0.00e+00`, Cramér's V = **0.219**, Odds Ratio = **3.191**.
- **Private so với Routed**: χ² = **2,543.6**, p = `0.00e+00`, Cramér's V = **0.034**, Odds Ratio = **1.146**.

> **Lưu ý phương pháp:** Do cỡ mẫu rất lớn (hơn 2,25 triệu quan sát) và các phiên lặp lại từ cùng ASN không hoàn toàn độc lập, `p-value` rất nhỏ phản ánh sai biệt trên tập mẫu quan sát; cần đọc ưu tiên **hệ số / Odds Ratio / Cramér's V** thay vì chỉ nhìn `p-value`.

## 3. Phân cụm K-Means++ quốc gia (n ≥ 500 quan sát) & ASN (n ≥ 200 quan sát)

- **Số quốc gia đủ ngưỡng**: 117 quốc gia. Silhouette Score khi thử K = 2..5: K=2: **0.391**, K=3: **0.415**, K=4: **0.396**, K=5: **0.372**. Chọn **K = 4** (Silhouette = **0.396**) để tách bạch đủ 4 hồ sơ hành vi SAV.
- **Số ASN đủ ngưỡng**: 1610 ASN (K = 4, Silhouette = **0.477**).

### Bảng hồ sơ 4 cụm quốc gia

| Cụm | Nhãn hồ sơ | Số quốc gia | Blocked | Rewritten | Received | Unknown | Ví dụ lớn nhất |
|---:|---|---:|---:|---:|---:|---:|---|
| 0 | Phụ thuộc NAT (Rewritten cao) | 13 | 14.5% | 57.0% | 6.8% | 21.8% | EGY, CMR, BHR, IRQ, PRI, ETH |
| 1 | SAV mạnh (Blocked cao) | 46 | 67.0% | 15.5% | 6.9% | 10.6% | USA, BRA, DEU, GBR, NLD, AUS |
| 2 | Không rõ cao (Unknown cao) | 11 | 31.3% | 18.6% | 5.4% | 44.8% | IDN, NOR, UGA, BTN, NGA, DOM |
| 3 | Nguy cơ cao (Received cao) | 47 | 44.1% | 37.2% | 7.6% | 11.1% | IND, CHN, TUR, FRA, POL, RUS |

### Bảng hồ sơ 4 cụm ASN

| Cụm | Nhãn hồ sơ | Số ASN | Blocked | Rewritten | Received | Unknown | Ví dụ lớn nhất |
|---:|---|---:|---:|---:|---:|---:|---|
| 0 | SAV mạnh (Blocked cao) | 778 | 81.2% | 8.2% | 4.2% | 6.4% | AS7922, AS14061, AS7018, AS21928, AS3320 |
| 1 | Không rõ cao (Unknown cao) | 196 | 21.0% | 6.1% | 2.8% | 70.1% | AS10745, AS26599, AS36352, AS33438, AS174 |
| 2 | Phụ thuộc NAT (Rewritten cao) | 405 | 27.3% | 60.0% | 6.0% | 6.8% | AS701, AS55836, AS4134, AS27699, AS2856 |
| 3 | Nguy cơ cao (Received cao) | 231 | 35.1% | 15.3% | 44.8% | 4.8% | AS24560, AS12222, AS268608, AS12083, AS20412 |

## 4. Liên hệ thực tiễn với cơ chế phối hợp cộng đồng (Collier & Clayton, 2025)

Từ kết quả phân cụm K-Means++, mô hình giúp **xác định mục tiêu ưu tiên** cho cơ chế phối hợp cộng đồng (*targeted notification & peer pressure*):

- **Quốc gia nhóm nguy cơ cao (`received` lớn nhất)**: `IND` (9,347 gói lọt, 13.5%), `CHN` (3,090 gói lọt, 7.4%), `POL` (2,367 gói lọt, 9.0%), `RUS` (1,847 gói lọt, 7.5%), `TUR` (1,823 gói lọt, 5.1%), `PRY` (1,790 gói lọt, 20.2%), `ZAF` (1,577 gói lọt, 8.5%), `KEN` (1,553 gói lọt, 11.5%).
- **ASN nhóm nguy cơ cao (`received` lớn nhất)**: `AS24560` (4,572 gói lọt, 46.2%), `AS20412` (2,015 gói lọt, 72.9%), `AS12222` (2,014 gói lọt, 49.4%), `AS268608` (1,613 gói lọt, 43.4%), `AS60432` (1,325 gói lọt, 75.8%), `AS14282` (1,309 gói lọt, 62.2%), `AS265466` (907 gói lọt, 44.1%), `AS267334` (900 gói lọt, 37.0%).

**Phạm vi diễn giải:** Kết quả mô hình **không** chứng minh quan hệ nhân quả cho một chiến dịch can thiệp cụ thể (vì bộ dữ liệu công khai không kèm mốc thời gian tham gia MANRS/Traceback của từng ASN), mà cung cấp bằng chứng định lượng để khoanh vùng nhóm mạng ưu tiên và thảo luận vai trò của cơ chế phối hợp cộng đồng.
