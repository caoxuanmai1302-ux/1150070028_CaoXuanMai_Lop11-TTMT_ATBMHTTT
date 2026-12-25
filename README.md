# CAIDA Spoofer – Source Address Validation (SAV) Analysis

Repository phục vụ bài nghiên cứu phân tích kết quả đo lường Source Address Validation (SAV) từ dữ liệu công khai CAIDA Spoofer.

## 1. Mục tiêu

- Tổ chức mã nguồn tải và xử lý dữ liệu CAIDA Spoofer.
- Thống kê kết quả theo loại phép thử, IPv4/IPv6, năm, quốc gia và ASN.
- Trực quan hóa phân bố trạng thái và độ bao phủ dữ liệu.
- Thảo luận giới hạn của phép đo và vai trò phối hợp cộng đồng trong triển khai SAV dựa trên tài liệu nghiên cứu liên quan.

**Phạm vi diễn giải:** Các thống kê trong repository là thống kê mô tả dữ liệu đo lường cộng đồng. Chúng không tự chứng minh rằng một hoạt động phối hợp cộng đồng đã gây ra thay đổi trong triển khai SAV.

## 2. Cấu trúc thư mục

```text
CAIDA-Spoofer-SAV-Analysis/
├── README.md
├── requirements.txt
├── .gitignore
├── .gitattributes
├── scripts/
│   ├── 01_download_spoofer.py
│   ├── 02_data_cleaning.py
│   ├── 03_data_analysis.py
│   ├── 04_visualization.py
│   └── 05_generate_report.py
├── data/
│   ├── raw/
│   └── processed/
├── results/
│   ├── figures/
│   └── tables/
├── docs/
└── report/
```

## 3. Yêu cầu môi trường

- Python 3.10 trở lên (đã định hướng tương thích với Python 3.14; nên kiểm tra thư viện trong môi trường thực tế).
- Git.
- Git LFS nếu đưa các tệp dữ liệu lớn vào repository.

Cài thư viện:

```powershell
python -m pip install -r requirements.txt
```

## 4. Chuẩn bị dữ liệu

### Cách A – Tải dữ liệu từ API

Từ thư mục gốc repository:

```powershell
python scripts/01_download_spoofer.py --after 2019-01-01 --before 2026-12-15 --page-size 1000
```

Mặc định tệp được lưu tại `data/raw/spoofer_raw.csv`.

### Cách B – Dùng dữ liệu đã tải

Chép `spoofer_raw.csv` vào:

```text
data/raw/spoofer_raw.csv
```

Sau đó bỏ qua bước tải và chạy bước làm sạch.

## 5. Chạy quy trình phân tích

Chạy lần lượt từ thư mục gốc:

```powershell
python scripts/02_data_cleaning.py
python scripts/03_data_analysis.py
python scripts/04_visualization.py
python scripts/05_generate_report.py
```

Kết quả được tạo tại:

- `data/processed/`: dữ liệu dạng dài và bảng kiểm tra chất lượng.
- `results/tables/`: bảng tổng hợp trạng thái, theo năm, quốc gia, ASN và độ bao phủ.
- `results/figures/`: biểu đồ PNG.
- `results/summary_report.md`: báo cáo tóm tắt tự động.

## 6. Git LFS cho tệp lớn

GitHub thông thường từ chối một tệp lớn hơn 100 MB. Nếu muốn lưu các CSV/JSON lớn bằng Git LFS:

```powershell
git lfs install
git lfs track "*.csv"
git lfs track "*.json"
git add .gitattributes
```

Sau đó mới thêm dữ liệu và commit:

```powershell
git add .
git status
git commit -m "Add CAIDA Spoofer SAV analysis project"
git push -u origin main
```

Kiểm tra hạn mức Git LFS của tài khoản trước khi tải các tệp lớn. Không commit `.venv`, mật khẩu, API token hoặc thông tin cá nhân.

## 7. Diễn giải dữ liệu và giới hạn

- `blocked`, `rewritten`, `received` và `unknown` là các trạng thái riêng biệt.
- Không gộp `unknown` vào `blocked`.
- Giá trị thiếu không được tự gán thành một trạng thái.
- Dữ liệu Spoofer là phép đo cộng đồng, không phải điều tra toàn bộ Internet.
- Nhiều phiên đo có thể đến từ cùng mạng/ASN; không mặc định xem mọi phiên là quan sát độc lập.
- Mức độ bao phủ IPv4 và IPv6 khác nhau; không kết luận IPv6 SAV tốt hơn chỉ từ tỷ lệ `blocked` nếu chưa xét quy mô và thành phần mẫu.
- Không dùng dữ liệu này một mình để kết luận quan hệ nhân quả giữa áp lực đồng cấp/phối hợp cộng đồng và mức triển khai SAV.
- Cần nêu rõ rằng dữ liệu công khai không nhất thiết bao gồm mọi chiều đo, đặc biệt không nên khẳng định đã đo đầy đủ inbound SAV nếu nguồn dữ liệu không hỗ trợ.

## 8. Nguồn dữ liệu và tài liệu

- CAIDA Spoofer: https://spoofer.caida.org/
- API công khai: https://api.spoofer.caida.org/sessions
- Bài nghiên cứu về can thiệp cộng đồng/peer pressure: Collier & Clayton (2025), *Peer(ing) Pressure: A Cybersecurity Intervention at Global Scale in the Internet Infrastructure*, DOI: https://doi.org/10.1093/cybsec/tyaf014

## 9. Tình trạng mã nguồn

Các script trong `scripts/` được viết lại thành quy trình có thể chạy tuần tự. Cần chạy thử với bản dữ liệu thực tế để xác nhận kết quả, phiên bản thư viện và giới hạn API trước khi dùng làm kết quả cuối cùng trong báo cáo học thuật.
