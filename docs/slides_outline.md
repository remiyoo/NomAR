# Đề cương slide (≤ 9 slide) — báo cáo 18/12/2026

Số lấy từ [`results/SUMMARY.md`](../results/SUMMARY.md). Trạng thái ghi trên từng slide.

| # | Slide | Nội dung | Nên nói | Không nên nói |
|---|---|---|---|---|
| 1 | Tiêu đề | NomAR — OCR Hán–Nôm theo hướng AR snapshot | nhóm, ngày | — |
| 2 | Bài toán & định vị | Hoành phi, văn bản Hán–Nôm khó đọc; chụp → nhận dạng → chữ và phiên âm chồng đúng vị trí | "camera snapshot AR" | "AR thời gian thực" |
| 3 | Hệ thống | Web React → FastAPI → PaddleOCR PP-OCRv5 trên **Tesla T4** (Kaggle) → thứ tự đọc → Unihan | GPU đã xác minh (`gpu:0`, không MOCK) | FakeBackend là OCR thật |
| 4 | Luồng camera | Preview → chụp → đóng băng khung → OCR → overlay theo `image_width/height` | Xác nhận của Human Reviewer 28/28; upload là dự phòng | Overlay "bám" chuyển động; chưa có ảnh/video trong repo (xem mục 7) |
| 5 | Kết quả OCR | raw CER **33,07%** (90 ảnh, nhãn UNVERIFIED); s2t 30,28%; hoành phi chụp thực tế 58,82% (13 ảnh) | raw là chính; nhãn chưa kiểm chứng; thiếu ký tự là lỗi chủ đạo | "CER đã xác nhận"; so với 27,52% lịch sử |
| 6 | Phiên âm | Unihan `kVietnamese`, giản→phồn; tra được ~86% chữ Hán | "tỷ lệ tra được" | "độ chính xác phiên âm"; âm đầu luôn đúng |
| 7 | Độ trễ | Bảng T6 trên T4: `server_ms` p50 75–218 ms (480–1280), tổng client p50 736–1 626 ms qua URL công khai; cold start 3,3 s | 20 lượt/cỡ, warm-up 2, URL công khai; `client_overhead` là phần ngoài server | "độ trễ mạng"; tăng tốc so với CPU; số tay 877 ms như benchmark |
| 8 | Giới hạn | Snapshot không tracking; thiếu ký tự; bố cục nhiều cột; nhãn chưa kiểm; chữ Nôm/viết tay; camera cần HTTPS | nêu thẳng các giới hạn | giấu hạn chế |
| 9 | Kết luận & hướng | Đã có: GPU thật, pipeline có test, bộ đánh giá tái lập, camera được người xác nhận. Tiếp theo: bằng chứng camera, nhãn kiểm chứng, tracking (P1) | phân biệt đã làm và chưa làm | hứa kết quả chưa đo |

## Bằng chứng phải có trước khi chiếu
- Slide 4: ảnh chụp màn hình hoặc video bước chụp → overlay (chưa có; Human Reviewer cung cấp). Nếu không có, slide ghi rõ là "xác nhận của người, chưa có bằng chứng hình ảnh".
- Slide 3, 5, 7: `results/evidence/r1_kaggle_tesla_t4_20261214/`, `results/eval_gpu/`, `results/bench_gpu/`.
- Hình minh họa polygon phía server: `results/evidence/overlay_server_render/` (render PIL, không phải camera — chỉ dùng để minh họa hợp đồng tọa độ).
