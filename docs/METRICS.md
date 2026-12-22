# METRICS — định nghĩa và giới hạn diễn giải

## CER (character error rate)
- Edit distance Levenshtein theo ký tự (code point) giữa ground truth (GT) và chuỗi dự đoán `text` của API (thứ tự đọc).
- **CER micro** = Σ edit distance / Σ số ký tự GT (không phải trung bình CER từng ảnh). GT rỗng: ảnh đóng góp số ký tự thừa vào tử số, 0 vào mẫu số; nếu tổng ký tự GT = 0 thì CER là `n/a`.
- **raw** (chính): so nguyên văn, không chuẩn hóa. Chữ phồn thể được giữ như GT.
- Chuẩn hóa (phụ, báo riêng, không thay raw): `nfkc_ws` (NFKC + bỏ khoảng trắng), `nfkc_ws_han` (+ chỉ giữ chữ Hán), `nfkc_ws_han_s2t` (+ giản→phồn bằng OpenCC). Chênh lệch giữa raw và các cấu hình này gộp nhiều phép chuẩn hóa; không diễn giải riêng là lỗi giản/phồn. Không xóa ký tự khó/hiếm để cải thiện CER.
- `before_reversal_raw`: CER khi không áp dụng bước đảo chuỗi trong từng khung ngang chữ Hán. Chỉ đo tác động của bước đảo trong khung, không phải toàn bộ thuật toán sắp thứ tự.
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

## Tracking (P1 — xem mục Live AR bên dưới)
`tracking_detector_iou` là độ nhất quán tracker–detector, **không** phải tracking accuracy. Jitter chỉ là độ rung khi camera đứng yên hoặc đã bù chuyển động. Không có ground-truth boxes thì không tuyên bố IoU tracking accuracy.

## Theo dõi Live AR (P1 — định nghĩa đo trong `web/scripts/eval_tracking.mjs`)
- **center err (px)**: khoảng cách giữa tâm polygon hiển thị và tâm ground truth tại cùng khung. Chỉ tính trên khung có kết quả.
- **IoU bbox**: IoU của bao trục-song-song giữa polygon hiển thị và ground truth; khung không có kết quả tính là 0. Báo cáo "khung IoU≥0,5" trên **toàn bộ** khung.
- **stale_frames**: số khung từ khung gửi OCR đến khi kết quả về. Được bù bằng biến đổi tích lũy từ khung gửi.
- **recovery (khung)**: từ cuối đoạn mất theo dõi đến khi kết quả mới được hiển thị = khung khóa + độ trễ bộ phát hiện − cuối đoạn mất.
- **tracking_detector_iou**: IoU bbox trung bình giữa track đang hiển thị và detection mới cùng hệ tọa độ. Đây là **độ nhất quán**, không phải accuracy.
- **jitter**: độ lệch chuẩn dịch chuyển tâm giữa khung liên tiếp, chỉ diễn giải trên cảnh tĩnh. Kết quả 0,001 px chỉ phản ánh thuật toán với nhiễu giả lập.
- **Hợp nhất văn bản**: tỷ lệ khung hiển thị đúng chữ (văn bản đa số theo track) so với văn bản kết quả mới nhất.
- Mọi số theo dõi hiện là **SYNTHETIC** (ground truth biến đổi đã biết). Không được gọi là tracking accuracy trên video thật khi chưa có ground truth thật.

## Đánh giá mở rộng trên NomNaOCR Validation

### Text Detection

- Sử dụng 594 ảnh gốc và đầu ra dt_polys.
- IoU được tính trên hình chữ nhật bao của polygon.
- Ngưỡng ghép cặp IoU >= 0,5.
- Ghép cặp một-một tham lam theo IoU giảm dần.
- Precision, Recall và F1 được tổng hợp micro.
- Mean IoU chỉ tính trên các cặp ghép thành công.

Annotation có transcription ### được bỏ qua.
Prediction chỉ khớp vùng bỏ qua và không khớp GT hợp lệ
không được tính là False Positive.

### Text Recognition

- Sử dụng 7.768 vùng chữ được cắt trực tiếp theo GT.
- Mô hình PP-OCRv5_server_rec.
- Xoay vùng chữ 90 độ ngược chiều kim đồng hồ nếu
  tỷ lệ chiều cao/chiều rộng >= 1,5.
- CER raw là tổng edit distance chia tổng số ký tự GT.
- Exact Match là tỷ lệ vùng chữ được nhận dạng
  chính xác toàn bộ.

Thực nghiệm này loại trừ ảnh hưởng của Text Detection
và Reading Order cấp trang.

### End-to-end OCR

- Đầu vào là 594 ảnh nguyên bản.
- Thực hiện Detection, Recognition và Reading Order.
- Sử dụng quy tắc đọc từ phải sang trái hiện tại.
- Ground truth được nối theo thứ tự annotation nguồn.
- CER raw là chỉ số chính.
- CER normalized được báo cáo riêng.
- Áp dụng quy tắc bỏ qua prediction chỉ khớp vùng ###.
- Báo cáo thêm CER khi giữ toàn bộ prediction và CER
  trên tập 566 ảnh không chứa vùng bỏ qua.

Các benchmark sử dụng cùng một manifest.
Không sử dụng tập validation để fine-tuning.