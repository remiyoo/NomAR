# MVP gate — P0 Snapshot MVP (ĐÓNG, cập nhật cuối 14/12/2026)

**P0 Snapshot MVP acceptance: PASS (đóng).** Phạm vi khóa theo quyết định đóng phát triển tính năng của người phụ trách. Lịch sử các trạng thái trung gian (PARTIAL, CHƯA ĐẠT, đóng tạm) được giữ nguyên trong `docs/AGENT_LOG.md`.

Nhãn bằng chứng: **[ART]** artifact trong repo, kiểm được · **[HVA]** xác nhận của Human Reviewer (agent không tự chạy) · **[AUTO]** test tự động · **[SYN]** đo trên dữ liệu tổng hợp · **DEFERRED / NOT_RUN** chưa làm theo quyết định phạm vi.

## Tiêu chí M1–M7 (plan §2)

| Mã | Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|---|
| M1 | Server module; PaddleBackend GPU cấu hình tường minh; FakeBackend; `/health` `/info` `/ocr`; test offline | **PASS** | [AUTO] 85 test Python · [ART] `results/evidence/r1_kaggle_tesla_t4_20261214/` (`actual_device: gpu:0`, `mock: false`) · `docs/R1_VERIFICATION.md` |
| M2 | Web upload và camera; preview, chụp, OCR, overlay khớp frame; coverage và latency | **PASS** | [HVA] R2 28/28 (chế độ snapshot; môi trường R2 không ghi) · [ART] `docs/img/camera_gpu_landscape.png`, `camera_gpu_portrait.png` (GPU, hai bố cục viewport) |
| M3 | Video/tracking (P1) | **DEFERRED** (một phần) | Theo dõi Live AR đo trên chuỗi tổng hợp [SYN]; clip video thật ≥3 NOT_RUN. Chi tiết: `docs/LIVE_AR_GATE.md` |
| M4 | Eval CER raw/normalized; coverage; latency GPU; header đầy đủ | **PASS** | [ART] `results/eval_gpu/` (SHA, `/info`, nhãn UNVERIFIED) · `results/bench_gpu/` (20 lượt đo/cỡ, warm-up 2) |
| M5 | `results/SUMMARY.md` là nguồn duy nhất | **PASS** | [ART] `results/SUMMARY.md` (mỗi số có nguồn, phạm vi, trạng thái) |
| M6 | README quickstart; API, METRICS, LIMITATIONS, DEMO_RUNBOOK; hướng dẫn camera/HTTPS | **PASS** | [ART] `README.md`, `docs/API.md`, `docs/METRICS.md`, `docs/LIMITATIONS.md`, `docs/DEMO_RUNBOOK.md` |
| M7 | Repo sạch: không dataset/model/video lớn; không tunnel URL/secret; `.gitignore` đầy đủ | **PASS** | Quét hostname tunnel và mẫu secret trên mọi file theo dõi và file mới (xem `docs/TASK_STATUS.md`); `.gitignore` gồm `.venv*/`, `node_modules/`, `server/data/`, `results/tracking/_cache/` |

## Tiêu chí gate P0 (plan §7)

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| M1–M2, M4–M7 có bằng chứng; M3 ghi rõ là hoãn | PASS | Bảng trên |
| `pytest -q` xanh; `npm run build` qua | PASS | 85 Python; 34 test thư viện frontend; build OK; lint exit 0 |
| PaddleBackend smoke inference trên GPU NVIDIA | PASS | [ART] R1 |
| `/info` và benchmark ghi `actual_device`, GPU, Paddle/PaddleOCR, CUDA/driver | PASS | [ART] `info.actual_device: gpu:0`, Tesla T4, driver 580.178.04, CUDA 13.0, paddle 3.3.1, paddleocr 3.8.0 |
| Không bật TensorRT/FP16/HPI trước khi baseline ổn định | PASS | Cấu hình baseline FP32 |
| Camera trên ≥1 thiết bị thật; capture, OCR, overlay khớp frame; bằng chứng trong repo | PASS | [HVA] + [ART] (ảnh GPU) |
| Upload ảnh hoạt động như fallback | PASS | [HVA] 6/6 (kiểm tra OCR ảnh tĩnh) |
| Launcher GPU và camera có bằng chứng | PASS | GPU: R1; camera: R2 và ảnh trong `docs/img/` |
| `results/SUMMARY.md` không có số thiếu nguồn hoặc trạng thái | PASS | Hiệu chỉnh cuối 14/12/2026 |
| Không `.mp4`, `node_modules`, `.venv`, `.DS_Store`, tunnel URL, secret trong Git | PASS | Quét cuối (M7) |
| Việc chưa xong được ghi trong `LIMITATIONS.md` và `AGENT_LOG.md` | PASS | `docs/LIMITATIONS.md` mục "Chưa làm / hoãn" |

## Ảnh bằng chứng — phân loại

| File | Backend | Vai trò |
|---|---|---|
| `camera_gpu_landscape.png` | GPU (Tesla T4) | Bằng chứng M2: chụp → OCR → overlay khớp, bố cục ngang |
| `camera_gpu_portrait.png` | GPU | Bằng chứng M2: viewport thứ hai (cùng khung 16:9, bố cục hẹp) |
| `fake_camera.png`, `fake_upload.png` | **MOCK** | Chỉ kiểm giao diện; **không** là bằng chứng OCR hay GPU |

## Điều kiện nhóm A/B/C — đã xử lý và gỡ khỏi gate
Nhóm A/B/C là danh mục đánh giá bên ngoài, không phải tác vụ đặt tên trong repo, nên không tìm định nghĩa. Các phát hiện kỹ thuật cụ thể được xử lý trong phiên này và ghi ở `docs/AGENT_LOG.md`: (1) diễn giải sai về loại lỗi chủ đạo trong phân tích lỗi OCR; (2) định nghĩa chuẩn hóa và `before_reversal_raw` quá rộng; (3) lỗi overlay khi track còn giữ khung neo đã hết hạn trong lịch sử, đã chứng minh bằng test hồi quy (sai 79 px trước khi sửa); (4) trạng thái R2/R3 và task không đồng bộ. Từ thời điểm này, A/B/C không còn là điều kiện của gate.

## Phạm vi
Gate này đóng cho **snapshot MVP**. Live AR là chức năng P1 thử nghiệm, có gate riêng `docs/LIVE_AR_GATE.md`. Đóng gate P0 không đồng nghĩa với hoàn thành nghiên cứu T5 đầy đủ.
