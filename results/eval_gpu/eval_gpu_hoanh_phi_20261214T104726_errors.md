# Phân tích lỗi — data/nom/label.csv

Trạng thái: **UNVERIFIED** (nhãn UNVERIFIED nên đây chỉ là phân tích tham khảo).

Ảnh: 13 · ký tự GT: 51 · thao tác sửa: 30 (thay thế 14, chèn 13, xóa 3) · CER raw ≈ 58.82%

Tỷ lệ thao tác: thay thế 46.7% · xóa 10.0% · chèn 43.3%.
Thay thế (ký tự GT bị đọc thành ký tự khác) là nhóm lớn nhất. Xóa (ký tự GT không có trong dự đoán) có thể do bỏ sót khi phát hiện hoặc khi nhận dạng; số liệu này không tách được hai nguyên nhân. Chèn (ký tự thừa) có thể do khung nhiễu hoặc tách dòng sai.

## Cặp nhầm lẫn phổ biến (GT → dự đoán; chỉ thao tác thay thế)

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

Chênh lệch raw − nfkc_ws_han_s2t gộp **nhiều phép chuẩn hóa** (NFKC, bỏ khoảng trắng, chỉ giữ chữ Hán, giản→phồn). Số liệu này không tách riêng được phần giản/phồn; không diễn giải chênh lệch là lỗi giản/phồn thuần túy.

