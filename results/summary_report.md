# Báo cáo tóm tắt phân tích CAIDA Spoofer – Source Address Validation (SAV)

- **Giai đoạn dữ liệu**: 2019–2026
- **Tổng số kết quả quan sát hợp lệ (long format)**: 2,255,500
- **Số quốc gia / vùng lãnh thổ**: 209

## 1. Tổng hợp kết quả theo trạng thái

| Trạng thái | Số lượng | Tỷ lệ trên tổng hợp lệ (%) |
|---|---:|---:|
| Blocked (Đã chặn) | 1,312,689 | 58.20% |
| Rewritten (Ghi đè) | 490,897 | 21.76% |
| Received (Nhận được) | 158,820 | 7.04% |
| Unknown (Không rõ) | 293,094 | 12.99% |
| **Tổng kết quả hợp lệ** | **2,255,500** | **100.00%** |

Tỷ lệ kết quả `blocked` chiếm **58.20%** trên tổng số kết quả hợp lệ không thiếu trong cả bốn trường phép thử.

## 2. Phân bố theo từng loại phép thử

| Trường phép thử | IP | Phạm vi | Blocked | Rewritten | Received | Unknown | Tổng hợp lệ | Blocked (%) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `privatespoof` | IPv4 | private | 460,338 | 261,721 | 14,816 | 126,630 | 863,505 | 53.31% |
| `routedspoof` | IPv4 | routed | 441,618 | 227,017 | 81,897 | 112,973 | 863,505 | 51.14% |
| `privatespoof6` | IPv6 | private | 214,686 | 1,322 | 22,729 | 25,508 | 264,245 | 81.25% |
| `routedspoof6` | IPv6 | routed | 196,047 | 837 | 39,378 | 27,983 | 264,245 | 74.19% |

## 3. Diễn giải và giới hạn phương pháp

- `unknown` được giữ thành một nhóm riêng biệt và **không** được gộp vào `blocked`.
- Các giá trị thiếu (missing) không được tự động gán thành trạng thái nào và bị loại khỏi mẫu số.
- Dữ liệu CAIDA Spoofer là dữ liệu đo lường cộng đồng, không phải cuộc điều tra toàn bộ Internet.
- Nhiều phiên đo có thể đến từ cùng một mạng/ASN; không mặc định xem mọi phiên là quan sát độc lập.
- Độ bao phủ giữa IPv4 và IPv6 khác nhau đáng kể; cần cân nhắc quy mô mẫu trước khi so sánh.
- Các số liệu mô tả này không tự chứng minh quan hệ nhân quả giữa áp lực đồng cấp/phối hợp cộng đồng và mức độ triển khai SAV.
- Kết quả công khai từ Spoofer không nên được diễn giải như phép đo đầy đủ về inbound SAV nếu nguồn dữ liệu không hỗ trợ.

## 4. Tệp kết quả đã tạo

- **Bảng CSV (`results/tables/`)**: `overall_status_summary.csv`, `yearly_status_summary.csv`, `yearly_data_coverage.csv`, `country_status_summary.csv`, `asn_status_summary.csv`
- **Biểu đồ PNG (`results/figures/`)**:
  - `01_overall_status_distribution.png`
  - `02_all_status_trends.png`
  - `03_blocked_trend_by_year.png`
  - `04_top_countries_blocked.png`
  - `05_data_coverage_by_year.png`

## 5. Tài liệu tham khảo

- CAIDA Spoofer: https://spoofer.caida.org/
- API công khai: https://api.spoofer.caida.org/sessions
- Collier, B., & Clayton, R. (2025). *Peer(ing) Pressure: A Cybersecurity Intervention at Global Scale in the Internet Infrastructure*. Journal of Cybersecurity. https://doi.org/10.1093/cybsec/tyaf014
