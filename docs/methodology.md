# Phương pháp xử lý dữ liệu

1. Thu thập các phiên đo từ API công khai CAIDA Spoofer theo khoảng thời gian.
2. Kiểm tra cấu trúc cột, kiểu dữ liệu, timestamp, ASN và các trường trạng thái.
3. Chuyển bốn trường trạng thái (`privatespoof`, `routedspoof`, `privatespoof6`, `routedspoof6`) sang dạng dài để thuận tiện tổng hợp.
4. Thống kê số lượng và tỷ lệ trạng thái theo loại phép thử, phiên bản IP, năm, quốc gia và ASN.
5. Tạo biểu đồ mô tả phân bố trạng thái và độ bao phủ theo thời gian.

## Quy ước dữ liệu

- Giữ riêng `blocked`, `rewritten`, `received` và `unknown`.
- Không biến giá trị thiếu thành `blocked` hoặc `unknown`.
- Tỷ lệ blocked được tính trên các kết quả không thiếu trong nhóm đang xét; cần đọc cùng số lượng quan sát.
- Phân tích theo ASN và quốc gia là mô tả, không mặc nhiên thể hiện toàn bộ mạng của quốc gia/ASN đó.
