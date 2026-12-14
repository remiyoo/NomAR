# MVP gate — đánh giá từng tiêu chí P0 (14/12/2026)

**Kết luận: MVP gate CHƯA ĐẠT.** Một tiêu chí bắt buộc chưa đạt về mặt hình thức: camera chưa có bằng chứng hình ảnh/video lưu trong repo. Xác nhận của Human Reviewer (R2, 28/28) được ghi nhận nhưng không thay thế bằng chứng lưu trữ mà plan §2 và §7 yêu cầu. Không tuyên bố hoàn thành MVP cho tới khi mục này được khắc phục.

Nhãn: **PASS** · **PARTIAL** (có một phần bằng chứng, thiếu phần còn lại) · **FAIL** · **BLOCKED** · **NOT_RUN**.

## Tiêu chí M1–M7 (plan §2)

| Mã | Tiêu chí | Kết quả | Bằng chứng / lý do |
|---|---|---|---|
| M1 | Server module; PaddleBackend GPU theo cấu hình tường minh; FakeBackend; `/health` `/info` `/ocr`; test offline | **PASS** | `pytest -q` 82 passed (offline); R1 GPU inference thật: `results/evidence/r1_kaggle_tesla_t4_20261214/` + `docs/R1_VERIFICATION.md`; `/info` live khớp bằng chứng |
| M2 | Web upload và camera; preview, chụp, OCR, overlay khớp frame; hiển thị coverage và latency | **PARTIAL** | Human Reviewer xác nhận 28/28 (`docs/R2_CAMERA_CHECKLIST.md`, `HUMAN_VERIFIED_PASS`). **Thiếu:** ảnh/video trong `docs/img/` hoặc `results/evidence/`; chưa ghi nhận kiểm 2 tỷ lệ viewport; chưa ghi thiết bị/trình duyệt. Overlay theo tọa độ server đã được kiểm bằng render phía server (xem dưới), không phải bằng trình duyệt |
| M3 | Video/tracking (P1) | **NOT_RUN** (hoãn có chủ đích) | Không làm trước khi P0 đạt; không có clip hợp lệ |
| M4 | Eval CER raw/normalized; coverage; latency GPU; header đầy đủ | **PASS** | `results/eval_gpu/` (CER theo điều kiện, nhãn UNVERIFIED, SHA, `/info`); `results/bench_gpu/` (latency GPU, 20 lượt/cỡ, warm-up 2) |
| M5 | `results/SUMMARY.md` là nguồn duy nhất, mọi số có nguồn | **PASS** | `results/SUMMARY.md` cập nhật với số thật và đường dẫn file |
| M6 | README quickstart; `docs/` có API, METRICS, LIMITATIONS, DEMO_RUNBOOK; hướng dẫn camera/HTTPS | **PASS** | `README.md`, `docs/API.md`, `docs/METRICS.md`, `docs/LIMITATIONS.md`, `docs/DEMO_RUNBOOK.md` |
| M7 | Repo sạch: không dataset/model/video lớn, không tunnel URL/secret, `.gitignore` đầy đủ | **PASS** (kiểm trước commit) | Không có URL tunnel thật trong file theo dõi/mới (quét theo hostname); không `.mp4`, `node_modules`, `.venv`; `results/` ~0.5 MB; xem bước Git checkpoint |

## Tiêu chí gate (plan §7)

| Tiêu chí | Kết quả | Ghi chú |
|---|---|---|
| M1–M2, M4–M7 (P0) có bằng chứng; M3 ghi rõ | **PARTIAL** | M2 thiếu bằng chứng hình ảnh lưu trong repo |
| `pytest -q server/tests` xanh; `npm run build` qua | **PASS** | 82 passed (server + eval); build OK sau `npm audit fix` |
| PaddleBackend smoke inference trên GPU NVIDIA | **PASS** | R1 |
| `/info` và benchmark ghi `actual_device`, GPU, Paddle/PaddleOCR, CUDA/driver | **PASS** | `info.actual_device: gpu:0`, `gpu_name: Tesla T4`, `nvidia_driver: 580.178.04`, `cuda_runtime: 13.0`, paddle 3.3.1 / paddleocr 3.8.0 |
| Không bật TensorRT/FP16/HPI trước khi baseline ổn định | **PASS** | cấu hình baseline FP32 mặc định |
| Camera chạy trên ≥1 browser/device thật; capture, OCR, overlay khớp frame; **bằng chứng lưu trong repo** | **PARTIAL** | Human attestation có; bằng chứng repo chưa có |
| Upload ảnh vẫn hoạt động như fallback | **PASS** (human attestation 6/6) | không có ảnh chụp lưu trong repo |
| Launcher GPU và camera có bằng chứng; R1/R2 chỉ khi cần | **PARTIAL** | GPU PASS; camera như trên |
| `results/SUMMARY.md` không có số thiếu nguồn/trạng thái | **PASS** | sau cập nhật |
| Không `.mp4`, `node_modules`, `.venv`, `.DS_Store`, tunnel URL, secret trong Git | **PASS** | xem M7 |
| Việc chưa xong ghi vào `docs/LIMITATIONS.md` và `AGENT_LOG.md` | **PASS** | |

## Bằng chứng phía server cho overlay (không phải camera)

`results/evidence/overlay_server_render/` chứa hai ảnh render bằng PIL từ polygon GPU thật. Mục đích: kiểm hợp đồng tọa độ (polygon nằm đúng vùng chữ trong ảnh gốc). Đây **không** phải kiểm thử trình duyệt hay camera.
- `tnvnpf-hp-001_gpu_polygons.png`: polygon phủ toàn bộ dòng chữ; kích thước khớp `image_width × image_height` = 461×164.
- `R1_gpu_polygons.png`: 47 khung trên ảnh không nhãn 600×450.

Quan sát từ render: khung bao trùm đúng dòng chữ, nhưng bộ nhận dạng chỉ trả 3 ký tự (测巨神) cho một dòng mà nhãn cho là 4 ký tự (神功叵測). Lỗi này thuộc nhóm xóa ký tự, khớp với phân tích lỗi T4.

## Việc còn lại để đạt gate
1. **Bắt buộc:** Human Reviewer cung cấp ảnh chụp màn hình hoặc video của bước chụp → overlay (ít nhất một lần, lý tưởng ở 2 tỷ lệ viewport), kèm thiết bị/trình duyệt. Agent sẽ lưu vào `docs/img/` và cập nhật M2.
2. **Bắt buộc:** xác nhận hoặc ghi nhận không kiểm 2 tỷ lệ viewport (M2 "Xong khi").
3. Tùy chọn: ghi thiết bị, hệ điều hành, trình duyệt, camera trước/sau vào R2.

Không có mục nào trong danh sách này được agent tự hoàn thành.
