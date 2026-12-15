# Đề cương trình bày — bản cuối (≤ 9 slide), 14/12/2026

Số lấy từ [`results/SUMMARY.md`](../results/SUMMARY.md). Mọi con số có nhãn trạng thái trên slide.

| # | Slide | Nội dung | Nên nói | Không nên nói |
|---|---|---|---|---|
| 1 | Tiêu đề | NomAR — OCR Hán–Nôm với camera AR (snapshot và theo dõi thử nghiệm) | nhóm, ngày | — |
| 2 | Bài toán và phạm vi | Hoành phi Hán–Nôm khó đọc; mục tiêu chụp → nhận dạng → phiên âm chồng đúng vị trí. Phạm vi đóng băng: snapshot + Live AR thử nghiệm | "snapshot AR" và "theo dõi cục bộ" | "AR thời gian thực trên mọi khung" |
| 3 | Kiến trúc | Web React (snapshot, Live AR, LK optical flow, RANSAC, bù trễ) → FastAPI → PaddleOCR PP-OCRv5 trên Tesla T4 → sắp thứ tự đọc → Unihan `kVietnamese` | GPU thật (`gpu:0`, không MOCK) | FakeBackend là OCR thật |
| 4 | Snapshot và tải ảnh | Chụp → đóng băng khung → OCR → overlay theo `image_width/height`; tải ảnh là dự phòng | Xác nhận của người: snapshot 28/28; ảnh GPU trong `docs/img/` | — |
| 5 | Live AR | Preview liên tục; OCR bất đồng bộ theo chu kỳ 2 s; theo dõi giữa các lần OCR; bù kết quả trễ; mất và tái bắt | Human Reviewer: 13/13 áp dụng trên ThinkPad L14 + Edge + GPU Tesla T4 | "nhận dạng thời gian thực"; accuracy trên video thật |
| 6 | Kết quả theo dõi (SYNTHETIC) | Sai số tâm: baseline 38,5 px; không bù 11,9 px; đầy đủ 0,04 px (chính xác) / 0,95 px (nhiễu 3 px); khung IoU≥0,5: 80% → 92% | nêu rõ đây là chuỗi tổng hợp có ground truth | accuracy trên video thật; FPS trình duyệt |
| 7 | Kết quả OCR | raw CER 33,07% (90 ảnh, UNVERIFIED); chuẩn hóa 30,28%; hoành phi chụp thực tế 58,82% (13 ảnh); thay thế 54,9% lỗi, xóa 41,4%, chèn 3,6% | raw là chính; nhãn chưa kiểm; lỗi chủ yếu là thay thế ký tự | "CER đã xác nhận"; so với 27,52% lịch sử |
| 8 | Độ trễ | `server_ms` p50 75–218 ms (cạnh 480–1280); tổng client p50 736–1 626 ms qua URL công khai; cold start 3,3 s | tách ba đại lượng: inference, server, request; `client_overhead` không phải network latency | tăng tốc so với CPU; số tay 877 ms là benchmark |
| 9 | Giới hạn, hoãn và kết luận | Chưa có clip video thật (T5 ≥3 clip hoãn); nhãn chưa kiểm; thứ tự đọc nhiều cột; phiên âm là tỷ lệ tra được; camera cần HTTPS | phân biệt đã làm, đã đo và chưa làm | hứa kết quả chưa đo |

## Bằng chứng cần có khi trình bày
- Slide 4: `docs/img/camera_gpu_landscape.png`, `camera_gpu_portrait.png` (GPU). Không dùng `fake_*.png` làm bằng chứng GPU.
- Slide 3, 7, 8: `results/evidence/r1_kaggle_tesla_t4_20261214/`, `results/eval_gpu/`, `results/bench_gpu/`.
- Slide 5, 6: `results/tracking/eval_tracking_2026-12-14T1219.md` (và bản tái lập `…T1237`); xác nhận 13/13 áp dụng là của người, không có video lưu trong repo.
- Hình minh họa tọa độ phía server: `results/evidence/overlay_server_render/` (render PIL; không phải camera).

## Demo
Thực hiện theo `docs/DEMO_RUNBOOK.md`, có phương án dự phòng nếu tunnel GPU không khả dụng.
