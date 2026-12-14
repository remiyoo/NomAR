# METRICS — định nghĩa và giới hạn diễn giải

## CER (character error rate)
- Edit distance Levenshtein theo ký tự (code point) giữa ground truth (GT) và chuỗi dự đoán `text` của API (thứ tự đọc).
- **CER micro** = Σ edit distance / Σ số ký tự GT (không phải trung bình CER từng ảnh). GT rỗng: ảnh đóng góp số ký tự thừa vào tử số, 0 vào mẫu số; nếu tổng ký tự GT = 0 thì CER là `n/a`.
- **raw** (chính): so nguyên văn, không chuẩn hóa. Chữ phồn thể được giữ như GT.
- Chuẩn hóa (phụ, báo riêng, không thay raw): `nfkc_ws` (NFKC + bỏ khoảng trắng), `nfkc_ws_han` (+ chỉ giữ chữ Hán), `nfkc_ws_han_s2t` (+ giản→phồn bằng OpenCC). Không xóa ký tự khó/hiếm để cải thiện CER.
- `before_reversal_raw`: CER nếu không đảo chuỗi trong khung ngang — chỉ để phân tích tác động sắp thứ tự.
- Báo theo `condition` và theo trạng thái nhãn (`VERIFIED`/`UNVERIFIED`). Nhãn UNVERIFIED ⇒ kết quả chỉ tham khảo.
- Nhãn không được lấy từ OCR/LLM/VLM. Ảnh biến thể cùng ảnh gốc luôn cùng split; `test-set` không dùng để train/tune.

## Phiên âm
`phien_am_coverage` = số chữ Hán tra được / tổng chữ Hán. **Không phải độ chính xác**: âm đầu của Unihan có thể là âm thuần Việt (源 → nguồn), chữ không tra được ra `[?]`.

## Độ trễ
| Đại lượng | Ý nghĩa |
|---|---|
| `inference_ms` | chỉ `backend.predict` |
| `server_ms` | từ khi handler bắt đầu đến khi dựng xong dữ liệu (không gồm parse multipart/serialize/mạng) |
| `request_total_ms` | client đo từ lúc gửi đến khi đọc xong JSON |
| `client_overhead_ms` | `request_total_ms − server_ms`: phần ngoài server (mạng, tunnel, mã hóa, parse); **không** phải độ trễ mạng riêng |
| cold start | `init_ms`, `first_inference_ms` trong `/info`, tách khỏi số sau warm-up |

Thống kê báo cáo: `mean`, `p50` (= median), `min`, `max`, `p95` (nearest-rank; chỉ báo khi n ≥ 20). Được tính lại từ từng lượt đo (`eval/stats.py`); không dùng số đã làm tròn để suy ngược.

Quy tắc: mỗi cấu hình một bảng riêng; warm-up ≥ 2 lượt/kích thước (lưu nhưng loại khỏi thống kê); ≥ 5 lượt hợp lệ; chỉ báo p95 khi ≥ 20 lượt; ít lượt thì báo median/min/max và từng lượt; không loại lượt chậm. GPU và CPU chỉ so sánh khi cùng máy/phiên bản/model/tiền xử lý/tập ảnh.

## Tracking (P1, chưa thực hiện)
`tracking_detector_iou` là độ nhất quán tracker–detector, **không** phải tracking accuracy. Jitter chỉ là độ rung khi camera đứng yên hoặc đã bù chuyển động. Không có ground-truth boxes thì không tuyên bố IoU tracking accuracy.
