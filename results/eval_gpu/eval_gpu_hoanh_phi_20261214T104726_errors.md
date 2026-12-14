# Phân tích lỗi — data/nom/label.csv

Trạng thái: **UNVERIFIED** (nhãn UNVERIFIED nên đây chỉ là phân tích tham khảo).

Ảnh: 13 · ký tự GT: 51 · thao tác sửa: 30 (thay thế 14, chèn 13, xóa 3) · CER raw ≈ 58.82%

Chèn nhiều = dự đoán thừa ký tự (ví dụ khung/nhiễu, tách sai dòng); xóa nhiều = bỏ sót chữ (phát hiện thiếu).

## Cặp nhầm lẫn phổ biến (GT → dự đoán)

| GT | dự đoán | số lần |
|---|---|---|
| 所 | 听 | 2 |
| 測 | 测 | 1 |
| 叵 | 巨 | 1 |
| 勸 | 劝 | 1 |
| 惡 | 恶 | 1 |
| 難 | 雅 | 1 |
| 德 | 福 | 1 |
| 葉 | 景 | 1 |
| 眾 | 泉 | 1 |
| 瀆 | 清 | 1 |
| 嶽 | 嵌 | 1 |
| 聖 | 星 | 1 |
| 靈 | 雪 | 1 |

## Ảnh có CER cao nhất

| CER ảnh | ảnh | điều kiện | sub | ins | del |
|---|---|---|---|---|---|
| 250.0% | tnvnpf-hp-007.jpg | hoanh_phi | 1 | 9 | 0 |
| 166.7% | tnvnpf-hp-012.jpg | hoanh_phi | 0 | 4 | 1 |
| 75.0% | tnvnpf-hp-001.jpg | hoanh_phi | 2 | 0 | 1 |
| 50.0% | tnvnpf-hp-011.jpg | hoanh_phi | 2 | 0 | 0 |
| 50.0% | tnvnpf-hp-005.jpg | hoanh_phi | 2 | 0 | 0 |
| 50.0% | tnvnpf-hp-004.jpg | hoanh_phi | 2 | 0 | 0 |
| 50.0% | tnvnpf-hp-002.jpg | hoanh_phi | 2 | 0 | 0 |
| 50.0% | tnvnpf-ct-004.jpg | hoanh_phi | 2 | 0 | 0 |
| 25.0% | tnvnpf-hp-009.jpg | hoanh_phi | 0 | 0 | 1 |
| 25.0% | tnvnpf-hp-008.jpg | hoanh_phi | 1 | 0 | 0 |

## Số khung dự đoán khác số annotation (dấu hiệu lỗi phát hiện/tách dòng)

Không có ảnh nào lệch số dòng (hoặc không cung cấp --labels).

## Tác động của chuẩn hóa

Chênh lệch raw − nfkc_ws_han_s2t cho biết phần lỗi do **khác dạng chữ giản/phồn** (model trả chữ giản, GT giữ phồn). Đây là lỗi quy ước ký tự, không phải lỗi nhận dạng hình ảnh hoàn toàn; báo cáo riêng.

