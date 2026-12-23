# METRICS — định nghĩa và giới hạn diễn giải

## CER (character error rate)
- Edit distance Levenshtein theo ký tự (code point) giữa ground truth (GT) và chuỗi dự đoán `text` của API (thứ tự đọc).
- **CER micro** = Σ edit distance / Σ số ký tự GT (không phải trung bình CER từng ảnh). GT rỗng: ảnh đóng góp số ký tự thừa vào tử số, 0 vào mẫu số; nếu tổng ký tự GT = 0 thì CER là `n/a`.
- **raw** (chính): so nguyên văn, không chuẩn hóa. Chữ phồn thể được giữ như GT.
- Chuẩn hóa (phụ, báo riêng, không thay raw): `nfkc_ws` (NFKC + bỏ khoảng trắng), `nfkc_ws_han` (+ chỉ giữ chữ Hán), `nfkc_ws_han_s2t` (+ giản→phồn bằng OpenCC). Chênh lệch giữa raw và các cấu hình này gộp nhiều phép chuẩn hóa; không diễn giải riêng là lỗi giản/phồn. Không xóa ký tự khó/hiếm để cải thiện CER.
- `before_reversal_raw`: CER khi không áp dụng bước đảo chuỗi trong từng khung ngang chữ Hán. Chỉ đo tác động của bước đảo trong khung, không phải toàn bộ thuật toán sắp thứ tự.
- Báo theo `condition` và theo trạng thái nhãn (`VERIFIED`/`UNVERIFIED`). Nhãn UNVERIFIED ⇒ kết quả chỉ tham khảo.
- Nhãn OCR không được lấy từ OCR/LLM/VLM. Ngoại lệ riêng của thí nghiệm dịch nghĩa Hán: nhãn AI_DRAFT, chỉ đánh giá thăm dò, chưa xác minh chuyên gia. Ảnh biến thể cùng ảnh gốc luôn cùng split; `test-set` không dùng để train/tune.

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

## Benchmark EraX

- Phiên đọc Nôm → Quốc ngữ: 50 dòng từ NomNaOCR validation căn chỉnh exact-match nguyên văn theo trang; seed 42. Nhãn DATASET_UNVERIFIED. Giữ ký tự PUA; báo nhóm có/không PUA riêng. Không đảm bảo không trùng dữ liệu tiền huấn luyện EraX.
- Dịch nghĩa Hán → tiếng Việt: 18 bản tham chiếu AI_DRAFT; không dùng phiên âm thay thế dịch nghĩa. 5 mẫu NEEDS_CONTEXT không tham gia benchmark. Chỉ đánh giá thăm dò, không phải nhãn chuyên gia.

Các metric tiếng Việt trong eval/translation_benchmark.py:
- CER = tổng edit distance ký tự / tổng ký tự tham chiếu (micro).
- WER = tổng edit distance token phân tách bằng khoảng trắng / tổng token tham chiếu (micro); với tiếng Việt đây là đơn vị tách theo khoảng trắng, không phải từ đã phân đoạn ngôn ngữ học.
- Exact Match: tỷ lệ chuỗi trùng toàn bộ.
- CER, WER, Exact Match dùng NFC và strip; giữ chữ hoa/thường, dấu câu và số thứ tự câu. Không bỏ lỗi bằng cách sửa nhãn theo dự đoán. Nếu làm sạch metadata tham chiếu, báo riêng và lưu quy tắc.
- BLEU và chrF: corpus_bleu và corpus_chrf mặc định của SacreBLEU 2.6.0, thang 0–100. Dịch đúng nghĩa có thể khác cách diễn đạt; BLEU/chrF/CER không thay thế đánh giá ngữ nghĩa bởi người.
- Success rate: số yêu cầu hợp lệ / số mẫu dự kiến; không phải accuracy. Lỗi API ghi problems, trạng thái INCOMPLETE; các metric khi đó chỉ trên mẫu xử lý được. Truncation được ghi riêng.

### Độ trễ dịch

- latency_ms: suy luận EraX; client_total_ms: thời gian gửi qua proxy loopback đến khi đọc xong JSON.
- 4 mẫu × 20 lượt đo, 3 warm-up/mẫu loại khỏi thống kê. p50/p95 dùng numpy.percentile mặc định (khác nearest-rank của benchmark OCR lịch sử); token/s = output_tokens / (latency_ms / 1000), báo trung bình từng lượt.
- Không bao gồm Cloudflare, OCR, thời gian stabilizing hoặc tracking trình duyệt; không suy rộng sang văn bản dài.

### OCR → EraX

- eval/translation_e2e.py: 50 Nôm (crop GT + viền trắng 8 px, giữ hướng) và 11 hoành phi (ảnh hoàn chỉnh); cả hai giới hạn cạnh dài 1280, OCR phải sang trái. So sánh với translation-only cùng ID, cùng tham chiếu. 7 câu DVSKTT không có vùng ảnh căn chỉnh nên không chạy.
- OCR CER: so ocr_text với source_text raw; không lẫn với CER tiếng Việt cuối pipeline. OCR rỗng tính là đầu ra dịch rỗng; lỗi vận hành ghi problems.
- pipeline_total_ms đo OCR + dịch qua tunnel, không bao gồm chuẩn bị ảnh, tracking hoặc chờ ổn định Live AR. Không gọi là FPS hay độ trễ mạng thuần túy.
