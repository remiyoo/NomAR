# LIMITATIONS — giới hạn đã biết (cập nhật 14/12/2026, sau R1 và R2)

## Đã xác minh (có bằng chứng)
- Inference PaddleOCR PP-OCRv5 trên Tesla T4 (Kaggle), `actual_device: gpu:0`, không MOCK — `docs/R1_VERIFICATION.md`.
- Luồng camera snapshot AR chạy được trên thiết bị thật — **chỉ theo xác nhận của Human Reviewer** (28/28, `docs/R2_CAMERA_CHECKLIST.md`). Agent không tự kiểm.

## Chưa xác minh hoặc chưa có bằng chứng lưu trữ
- **Không có ảnh chụp màn hình hay video** của bước camera → overlay trong repo. Gate M2 chưa đạt về hình thức (`docs/MVP_GATE.md`).
- Chưa ghi nhận kiểm **hai tỷ lệ viewport** và **camera trước/mirror** trong báo cáo R2.
- Thiết bị, hệ điều hành, trình duyệt của phiên R2 chưa được ghi.
- Không có số CPU để đối chiếu với GPU; không tuyên bố tăng tốc.
- Chưa đo riêng độ trễ mạng/tunnel; `client_overhead_ms` là phần còn lại, không phải network latency.
- Chưa có log `nvidia-smi` nguyên văn trong lúc suy luận (chỉ có số đo bộ nhớ GPU).
- Xác minh GPU dựa trên heuristic (bộ nhớ GPU tăng + PID); không dùng profiler.
- Phiên GPU là **Kaggle**, không phải Colab.
- Server không trả git SHA qua `/info`; việc server chạy đúng commit `07a09d1f` được suy ra từ bằng chứng khởi động, không kiểm trực tiếp qua API.

## Nhãn và đánh giá
- **Mọi nhãn đều UNVERIFIED** (test-set, `data/nom/label.csv`). Kết quả CER chỉ tham khảo.
- Không có ground truth cho `real-images/` (R1–R10): chỉ có dự đoán, không có CER.
- Nhãn hoành phi chỉ phủ một phần chữ hiển thị trong một số ảnh (giả thuyết cho `tnvnpf-hp-007`: mô hình đọc thêm chữ ngoài nhãn → bị tính là lỗi chèn). Chưa kiểm chứng.
- Số CER lịch sử 27,52% (60 ảnh, cắt dòng) **không tái lập**; không so trực tiếp với 33,07% (90 ảnh, toàn ảnh).
- Chữ giản/phồn và dạng biến thể (爲→為, 參→参, 賜→赐): model trả dạng giản hoặc biến thể, GT giữ phồn. Chuẩn hóa giản→phồn giảm CER khoảng 2,8 điểm; phần còn lại là lỗi nhận dạng/quy ước ký tự, báo riêng.

## Nhận dạng (từ phân tích lỗi T4)
- **Thiếu ký tự là lỗi chủ đạo**: 1 833 xóa / 4 423 thao tác sửa (41%); chèn thừa chỉ 161 (4%).
- Khung đôi khi bao đúng dòng chữ nhưng nhận dạng ít hơn số chữ thực (ví dụ `tnvnpf-hp-001`: khung phủ cả dòng, đọc 3 ký tự thay vì 4).
- Số khung không khớp số annotation: 31/90 bằng nhau, 33 ít hơn, 26 nhiều hơn → phát hiện/tách dòng chưa ổn định.
- Ảnh mờ, phối cảnh và xoay làm tăng lỗi (xoay tệ nhất, 35,26%).
- Ảnh hoành phi chụp thực tế (13 ảnh) có CER 58,82% — kém hơn nhiều so với ảnh trong test-set.

## Thứ tự đọc
Quy tắc hiện có (giữ nguyên theo AGENTS.md): sắp theo `(-cx, cy)`, đảo chuỗi khung ngang chủ yếu chữ Hán. Bố cục nhiều cột/khung dễ đọc sai thứ tự. Trên `hoành phi.jpeg` (CPU, trước đó): khung thô `南越教佛, 流, 光, 德, 極北通` ghép thành `德流佛教越南通北極光`. Trên bộ đánh giá, tác động sắp thứ tự không đáng kể (`before_reversal_raw` 33,09% so với 33,07%).

## Phiên âm
Nguồn Unihan `kVietnamese`, lấy âm đầu: có thể là âm thuần Việt (源 → nguồn). 北 không có trong Unihan nên bổ sung thủ công `北→bắc` (`server/phien_am_overrides.tsv`, chưa người kiểm). Chữ không tra được ra `[?]` (trong ảnh thật nhiều chữ Nôm/chữ hiếm). Coverage 86% là tỷ lệ tra được, **không phải độ chính xác**.

## Phạm vi sản phẩm
- Chỉ là **camera snapshot AR**: OCR sau khi chụp; overlay gắn với đúng khung đã chụp; không tracking, không overlay liên tục. `scripts/video_demo.py` (optical flow) chưa chạy/đo.
- Chỉ chữ Hán in/khắc/sơn trong phạm vi đánh giá. Không chữ Nôm thuần, chữ viết tay, dịch nghĩa.
- Điện thoại truy cập web qua `http://IP-LAN` bị trình duyệt chặn camera (cần HTTPS). Trang HTTPS không gọi được backend `http://` (mixed content).
- URL tunnel là **tạm thời** và đã có lần lỗi HTTP 429 khi tạo; không được hardcode hay commit.

## Backend và vận hành
- Khóa suy luận trong một process; một worker. Chưa kiểm tải đồng thời có kiểm soát trên GPU.
- PaddleOCR 3.8.0 từng tự chuyển GPU→CPU bằng cảnh báo khi không có GPU; `PaddleBackend` đã chặn hành vi này, đã kiểm trên runtime thật (không fallback xảy ra).
- Hai GPU T4 có sẵn nhưng chỉ dùng `gpu:0`.
- CORS mặc định `*` (API không dùng cookie). Nên siết khi triển khai thật.
- Ảnh nguồn trong repo nhỏ (≤ 1000 px): cỡ 1024/1280 trong benchmark phóng to ảnh.
- `npm audit`: đã xử lý bằng `npm audit fix` không phá vỡ (0 lỗ hổng sau sửa, lint/build/test vẫn xanh). `pip-audit` chưa chạy.

## Live AR (P1, thử nghiệm)
- Đây là **theo dõi cục bộ** giữa các lần OCR. OCR chạy theo chu kỳ (mặc định 2 giây), không trên mọi khung. Không được gọi là nhận dạng thời gian thực.
- Đánh giá theo dõi chỉ trên chuỗi tổng hợp từ một ảnh thật, chuyển động mượt, bộ phát hiện giả lập (hoàn hảo hoặc nhiễu ±3 px). Chưa có clip camera thật nào; plan T5 yêu cầu ≥3 clip thật (NOT_RUN).
- Jitter 0,001 px là của thuật toán với nhiễu giả lập; camera thật (phơi sáng, rolling shutter, autofocus) chưa được đo.
- Theo dõi có thể mất khi chuyển động nhanh, mờ mạnh, ánh sáng thay đổi, hoặc che khuất; khi đó chuỗi khởi động lại và chờ OCR (≈ 7 khung ở đánh giá tổng hợp, cộng thời gian mạng).
- Đối tượng phẳng và kết cấu đủ nhiều được ưu tiên; khung trơn (tường, nền một màu) có thể không đủ điểm đặc trưng và gây mất theo dõi.
- Hợp nhất văn bản dùng bỏ phiếu đơn giản theo IoU; không phải mô hình thời gian đầy đủ. Lỗi OCR có hệ thống (ví dụ luôn sai một chữ) không được sửa bằng bỏ phiếu.
- Mỗi khung trong trình duyệt phụ thuộc máy; số 8,7 ms là đo trên Node, không phải trình duyệt.
- Camera sau được dùng ở chế độ Live AR; mirror và camera trước không được kiểm riêng cho Live AR.
