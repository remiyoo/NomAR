# LIMITATIONS — giới hạn đã biết và hạng mục hoãn (cập nhật 24/12/2026)

## 1. Đã xác minh (có bằng chứng)
- Suy luận PaddleOCR PP-OCRv5 trên Tesla T4 (Kaggle), `actual_device: gpu:0`, không MOCK — artifact `results/evidence/r1_kaggle_tesla_t4_20261214/`, `docs/R1_VERIFICATION.md`.
- Chế độ snapshot và Live AR trên thiết bị thật — **xác nhận của Human Reviewer**, không do agent thực hiện: snapshot 28/28 (`docs/R2_CAMERA_CHECKLIST.md`); Live AR 13/13 áp dụng (`docs/R3_LIVE_AR_CHECKLIST.md`; mục gương N/A).
- Ảnh snapshot trên GPU (`docs/img/camera_gpu_*.png`) — artifact thị giác.
- Đánh giá OCR, benchmark GPU và đánh giá theo dõi tổng hợp — artifact trong `results/`.

## 2. Chưa xác minh hoặc chưa có bằng chứng
- Agent không tự chạy trình duyệt hay camera vật lý. Mọi kết luận về giao diện là xác nhận của người.
- Chưa có clip video thật; chưa đo accuracy theo dõi trên video thật; chưa đo jitter trên camera thật.
- Môi trường của R2 (thiết bị, trình duyệt) không được ghi. Môi trường R3 được ghi đầy đủ.
- Phiên OCR ban đầu chưa có log nvidia-smi trong lúc suy luận; phiên Dual GPU có snapshot nvidia_smi_dual.txt và đối chiếu PID/UUID; không có profiler hoặc đo VRAM đỉnh.
- Phiên GPU là **Kaggle**, không phải Colab.
- `/info` không trả git SHA; việc server chạy đúng commit `07a09d1f` được suy ra từ bằng chứng khởi động, không kiểm trực tiếp qua API.
- Không có số CPU để đối chiếu với GPU; không tuyên bố tăng tốc.
- Chưa đo riêng độ trễ mạng/tunnel. `client_overhead_ms` = `request_total_ms − server_ms` gồm mạng, tunnel, mã hóa và phân tích JSON; không phải độ trễ mạng riêng.

## 3. Nhãn và đánh giá OCR
- **Mọi nhãn đều UNVERIFIED** (`data/test-set`, `data/nom/label.csv`). Kết quả CER chỉ mang tính tham khảo, không phải benchmark đã xác nhận.
- `real-images/` (R1–R10) không có nhãn: chỉ có dự đoán, không có CER.
- Nhãn hoành phi có thể chỉ phủ một phần chữ hiển thị (giả thuyết cho `tnvnpf-hp-007`, chưa kiểm).
- **CER lịch sử 27,52% không tái lập và không so trực tiếp** với 33,07% (khác bộ ảnh, khác phương pháp cắt dòng).
- Chuẩn hóa raw → `nfkc_ws_han_s2t` (giảm ~2,8 điểm) gộp nhiều phép: NFKC, bỏ khoảng trắng, chỉ giữ chữ Hán, giản→phồn. Không diễn giải riêng là lỗi giản/phồn.
- Pronunciation coverage là tỷ lệ chữ tra được trong bảng, **không phải độ chính xác phiên âm**.

## 4. Phân tích lỗi OCR (bộ test-set, 4 423 thao tác sửa)
- **Thay thế ký tự là nhóm lớn nhất**: 2 429 (54,9%). Nhiều cặp là biến thể dạng chữ (爲/為, 參/参, 賜/赐) và giản/phồn.
- **Xóa** (ký tự GT không có trong dự đoán): 1 833 (41,4%). Số liệu hiện có không tách được nguyên nhân giữa phát hiện và nhận dạng; không quy riêng cho khâu phát hiện.
- **Chèn** (ký tự thừa): 161 (3,6%).
- Số khung dự đoán khác số annotation: 31/90 bằng nhau, 33 ít hơn, 26 nhiều hơn.
- Ví dụ: `tnvnpf-hp-001` — khung bao đúng dòng chữ nhưng nhận dạng 3 ký tự thay vì 4, có một ký tự sai.
- Xoay, mờ và phối cảnh làm tăng lỗi; xoay tệ nhất (35,26%).
- Ảnh hoành phi chụp thực tế (13 ảnh) có raw CER 58,82%, cao hơn nhiều so với bộ test-set.

## 5. Thứ tự đọc
- Quy tắc hiện có giữ nguyên: sắp theo `(-cx, cy)`; đảo chuỗi trong từng khung ngang chủ yếu chữ Hán.
- Bố cục nhiều cột hoặc nhiều khung có thể đọc sai thứ tự. Ví dụ trên `hoành phi.jpeg` (CPU, trước đó): khung thô `南越教佛, 流, 光, 德, 極北通` thành `德流佛教越南通北極光`.
- `before_reversal_raw` (33,09%) chỉ đo khi **không áp dụng bước đảo chuỗi trong từng khung**. Nó không đo toàn bộ thuật toán sắp thứ tự, và chênh lệch 0,02 điểm không nói lên điều gì về thứ tự khung.

## 6. Phiên âm
- Nguồn Unihan `kVietnamese`, lấy **âm đầu tiên** khi có nhiều âm (138 mã điểm). Âm đầu có thể là âm thuần Việt (源 → nguồn).
- 北 không có trong Unihan nên bổ sung thủ công `北→bắc` (`server/phien_am_overrides.tsv`); chưa người kiểm.
- Chữ không tra được ra `[?]` (nhiều chữ Nôm và chữ hiếm trong ảnh thật).

## 7. Snapshot và camera
- Snapshot: OCR sau khi chụp; overlay gắn với đúng khung đã chụp; không theo dõi.
- Chỉ kiểm hai bố cục viewport (ngang, dọc) với khung 16:9. Chưa kiểm tỷ lệ khung hình khác.
- Điện thoại qua `http://IP-LAN` bị trình duyệt chặn camera; cần HTTPS. Trang HTTPS không gọi được backend `http://` (mixed content).
- URL tunnel là tạm thời; đã có lỗi HTTP 429 khi tạo. Không được hardcode hay commit.

## 8. Live AR (P1, thử nghiệm)
- Đây là **theo dõi cục bộ** giữa các lần OCR theo chu kỳ (mặc định 2 giây). Không phải nhận dạng thời gian thực trên mọi khung.
- Đánh giá theo dõi chỉ trên chuỗi tổng hợp (một ảnh thật, chuyển động mượt, bộ phát hiện giả lập chính xác hoặc nhiễu ±3 px). Chưa có clip thật.
- Jitter 0,001 px là của thuật toán với nhiễu giả lập; camera thật chưa đo.
- Mất theo dõi khi chuyển động nhanh, mờ mạnh, ánh sáng đổi, bị che, hoặc cảnh trơn không đủ điểm đặc trưng. Khi đó chuỗi khởi động lại và chờ OCR (≈ 7 khung ở đánh giá tổng hợp, cộng thời gian mạng và OCR).
- Khi camera hướng vào cảnh không có điểm đặc trưng, hệ thống không gửi OCR cho đến khi có điểm đặc trưng. Đây là hành vi có chủ đích, không phải lỗi.
- Hợp nhất văn bản bỏ phiếu theo IoU; không phải mô hình thời gian đầy đủ. Lỗi OCR có hệ thống (sai đều một chữ) không được sửa bằng bỏ phiếu.
- Số 8,7 ms là đo trên Node.js, không phải FPS trình duyệt.
- Live AR dùng camera sau và không có đường lật gương; mục gương (R3 #12) là N/A ngoài phạm vi đóng băng.

## 9. Backend và vận hành
- Khóa suy luận trong một process; một worker. Chưa kiểm tải đồng thời có kiểm soát trên GPU.
- PaddleOCR 3.8.0 từng tự chuyển GPU→CPU kèm cảnh báo; `PaddleBackend` chặn hành vi này và đã kiểm trên runtime thật (không xảy ra fallback).
- Phiên OCR ban đầu chỉ dùng GPU 0. Phiên Dual GPU sau đó đã kiểm PID/UUID: OCR GPU vật lý 0, EraX GPU vật lý 1 (mỗi process thấy GPU logic 0). Chưa benchmark tải đồng thời nhiều người dùng.
- CORS mặc định `*` (API không dùng cookie). Nên siết khi triển khai thật.
- Ảnh nguồn trong repo nhỏ (≤ 1000 px): cỡ 1024/1280 trong benchmark là phóng to ảnh.
- `npm audit`: 0 lỗ hổng sau `npm audit fix` không phá vỡ. `pip-audit` chưa chạy.

## 10. Lỗi nhỏ đã biết (không chặn demo)
- Mốc trước tích hợp EraX từng ghi nhận race có thể xảy ra với busyRef khi dừng/bật nhanh. Code tích hợp mới kiểm tra controller và chỉ giải phóng slot của request tương ứng; cần kiểm lại trường hợp dừng/bật nhanh trong kiểm thử cuối, chưa có kết quả stress test.
- Lớp preview canvas trong Live AR dùng lớp CSS chung với snapshot; tỷ lệ hiển thị trên viewport rất cao chưa được đo riêng ngoài kiểm tra của người.

## 11. Hạng mục hoãn (Deferred work — không thuộc phạm vi đóng băng)
- Đánh giá định lượng trên ít nhất ba clip video thật (plan T5).
- Mở rộng thí nghiệm robustness theo dõi (chuyển động nhanh, ánh sáng, nhiều mục tiêu).
- Tối ưu độ phân giải OCR giữa độ chính xác và độ trễ.
- Cải thiện thuật toán sắp thứ tự đọc (bố cục nhiều cột và nhiều khung).
- Cải thiện từ điển phiên âm (đa âm, chữ Nôm, kiểm chứng bởi người đọc được chữ Hán-Nôm).
- Nắn phối cảnh (perspective rectification).
- So sánh các mô hình chuyên Hán-Nôm.
- Fine-tune OCR.
- Triển khai trên di động.
- AR nâng cao và tái dựng 3D.

## Hạn chế của benchmark NomNaOCR mở rộng

- Ground truth được lấy từ NomNaOCR và chưa được
  kiểm chứng thủ công độc lập về nội dung (UNVERIFIED).

- Mô hình PP-OCRv5 chưa được fine-tune chuyên biệt
  cho chữ Nôm trong thực nghiệm này.

- Detector gặp khó khăn trên một số nhóm văn bản,
  đặc biệt là Truyện Kiều 1872, với F1-score 1,05%.

- Recognition trên các tác phẩm chữ Nôm có CER
  cao hơn trên nhóm Đại Việt sử ký toàn thư.

- IoU sử dụng hình chữ nhật bao thay vì polygon IoU.

- Recognition sử dụng vùng chữ GT và quy tắc xoay
  cố định, do đó chưa phản ánh đầy đủ lỗi định vị
  vùng chữ trong điều kiện thực tế.

- CER End-to-end chịu ảnh hưởng kết hợp của Detection,
  Recognition và Reading Order.

- Cấu hình chuẩn hóa chỉ giữ ký tự Hán có thể loại bỏ
  các ký tự Nôm thuộc vùng Unicode Private Use Area.
  CER raw được giữ làm chỉ số chính.

- Chưa thực hiện Error Analysis chuyên sâu,
  tối ưu ngưỡng Detection hoặc fine-tuning.

- Các thực nghiệm mở rộng tập trung vào chất lượng OCR.
  Chưa đo lại độ trễ API và hiệu năng Live AR.

## Hạn chế của EraX và pipeline dịch (2026-12-24)

- Dịch nghĩa Hán thường thành phiên âm Hán–Việt; chưa tối ưu prompt, fine-tune hay so sánh mô hình khác. Không khẳng định mọi kết quả là bản dịch nghĩa đúng.
- Nôm → Quốc ngữ là phiên đọc, không đồng nhất với dịch nghĩa Hán. 50 dòng từ tác phẩm phổ biến có thể đã xuất hiện khi tiền huấn luyện; không có bằng chứng loại trừ trùng dữ liệu huấn luyện.
- Nhãn Nôm từ dataset chưa được kiểm tra độc lập (DATASET_UNVERIFIED); 5 tham chiếu có số thứ tự dòng, giữ nguyên số liệu chính. Nhóm có PUA có kết quả thấp hơn nhưng nội dung/nhãn khác nhau, chưa chứng minh quan hệ nhân quả.
- 18 tham chiếu Hán là AI_DRAFT, chưa kiểm định chuyên gia; 5 mẫu thiếu ngữ cảnh bị loại trước đánh giá. Metric tương đồng bề mặt không đo đầy đủ tính đúng nghĩa. Nhóm DVSKTT rất nhỏ.
- OCR errors lan truyền xuống EraX; ký tự hiếm, PUA, giản/phồn, lỗi sắp xếp và ký tự thiếu/thừa làm giảm kết quả. Benchmark 50 vùng chữ có crop GT; không phải toàn trang. 11 hoành phi là tập con; 7 câu DVSKTT chưa căn chỉnh ảnh nên không có end-to-end.
- Độ trễ EraX chỉ đo 4 câu ngắn qua proxy nội bộ, không đo chất lượng phục vụ nhiều người, không đo p95 của toàn Live AR sau tích hợp.
- Live AR chờ 2 kết quả OCR liên tiếp giống nhau; có thể chờ lâu hoặc không dịch nếu OCR dao động. Cache tối đa 100 mục trong phiên, không chia sẻ với Snapshot. Một yêu cầu đang xử lý trong bộ điều phối Live AR; không phải bảo đảm một request trên toàn hệ thống.
- Giới hạn 500 ký tự request, 1024 input token, 128 output token; nội dung dài và bị cắt ngắn cần xử lý riêng. Dịch qua tunnel tạm thời, API công khai không xác thực; chỉ dùng demo, không triển khai production như hiện trạng.
- Launcher Dual GPU cập nhật cần xác nhận chạy trên runtime mới; giữ lại notebook OCR-only. Không tự fallback CPU cho EraX.
