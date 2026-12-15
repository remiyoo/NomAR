# NomAR — Báo cáo cuối (FINAL_REPORT)

Phiên bản: bản hoàn thiện, 14/12/2026. Nhánh `demo`. Phạm vi đóng băng: snapshot OCR GPU và Live AR thử nghiệm. Không có tính năng mới sau thời điểm này.

## 1. Mục tiêu dự án
NomAR là hệ thống OCR Hán–Nôm (hoành phi và chữ in/khắc/sơn) theo hướng Augmented Reality. Mục tiêu MVP: người dùng chụp hoặc tải ảnh, hệ thống nhận dạng bằng PaddleOCR PP-OCRv5 trên GPU, sắp thứ tự đọc, tra phiên âm Hán–Việt, và vẽ kết quả lên đúng khung hình đã chụp. Mục tiêu mở rộng (P1): giữ overlay bám chữ khi camera di chuyển giữa các lần nhận dạng.

## 2. Phạm vi đã triển khai (đóng băng)
- Suy luận PaddleOCR PP-OCRv5 (det và rec) trên NVIDIA GPU, chọn thiết bị tường minh `gpu:0`; không tự fallback sang CPU.
- Tải ảnh lên và OCR (chức năng dự phòng và kiểm thử).
- Chụp snapshot từ camera: preview, chụp, đóng băng khung, OCR, overlay.
- Tra phiên âm Hán–Việt từ Unihan `kVietnamese`, có bổ sung thủ công và dự phòng giản→phồn OpenCC.
- Live AR (thử nghiệm): preview liên tục, theo dõi bằng luồng quang học Lucas–Kanade, ước lượng biến đổi tương tự bằng RANSAC, OCR bất đồng bộ theo khóa, bù trễ cho kết quả đến muộn, phát hiện mất theo dõi và tái bắt, hợp nhất thời gian (temporal fusion).
- Đánh giá: CER (raw chính; chuẩn hóa phụ), benchmark độ trễ GPU, đánh giá theo dõi tổng hợp (SYNTHETIC).
- Không thuộc phạm vi: fine-tune, nắn phối cảnh, mô hình chuyên Hán-Nôm, di động, AR 3D (xem mục 10).

## 3. Kiến trúc hệ thống

```mermaid
flowchart LR
  subgraph Browser[Frontend React/Vite - localhost]
    SN[Snapshot: chụp, đóng băng, overlay SVG]
    LV[Live AR: preview RAF, theo dõi LK+RANSAC, LiveController]
  end
  subgraph Server[Backend FastAPI - Kaggle Tesla T4]
    API[/ocr · /info · /health/]
    PB[PaddleBackend: PP-OCRv5 det+rec, gpu:0]
    ORD[sắp thứ tự đọc]
    PA[phiên âm Unihan kVietnamese + OpenCC]
  end
  SN -- JPEG khung đóng băng --> API
  LV -- khóa 640 px, tối đa 1 yêu cầu bay --> API
  API --> PB --> ORD --> PA --> API
  API -- boxes, text, phien_am, image_width/height --> SN
  API -- kết quả trễ, bù theo chuỗi biến đổi --> LV
```

Thành phần chính:
- `server/app.py`: `/health`, `/info`, `/ocr` (EXIF, giới hạn kích thước, lỗi có kiểm soát).
- `server/ocr_backend.py`: `PaddleBackend` (chọn thiết bị tường minh, kiểm bằng bộ nhớ GPU và PID), `FakeBackend` (MOCK, xác định).
- `server/ordering.py`, `server/phien_am_service.py`, `server/build_unihan.py`: sắp thứ tự, phiên âm, dựng bảng Unihan.
- `web/src/App.jsx`: chế độ Chụp ảnh và Live AR; `web/src/ResultView.jsx`: overlay snapshot.
- `web/src/LiveAR.jsx`: vòng lặp camera, gửi khóa OCR, vẽ overlay.
- `web/src/lib/tracker.js`, `liveController.js`, `camera.js`, `api.js`, `geometry.js`, `synthetic.js`.
- `eval/`: CER, parser nhãn, đánh giá OCR qua API, benchmark, phân tích lỗi, chuẩn bị cache theo dõi.
- `web/scripts/eval_tracking.mjs`: đánh giá theo dõi tổng hợp.

## 4. Pipeline OCR
1. Khung ảnh (tải lên hoặc chụp) được thu về cạnh dài tối đa (mặc định 1280 cho snapshot; 640 cho Live AR).
2. Server giải mã, áp dụng EXIF, chuyển RGB→BGR.
3. PaddleOCR PP-OCRv5 server det và rec trên GPU (`gpu:0`), FP32, không TensorRT/FP16/HPI. Khóa suy luận trong một process.
4. Sắp thứ tự đọc: theo `(-cx, cy)` với hướng phải→trái; khung ngang chủ yếu chữ Hán được đảo chuỗi trong khung; khung dọc và chữ Latin/số giữ nguyên.
5. Phiên âm từng chữ: Unihan `kVietnamese` (âm đầu tiên), dự phòng OpenCC s2t, bổ sung thủ công 北→bắc. Chữ không tra được ra `[?]`. `phien_am_coverage` là tỷ lệ tra được.
6. Trả JSON với `points`, `image_width/height`, `server_ms`, `inference_ms`, `mock`, `backend`.

## 5. Pipeline Live AR
- **Preview và tốc độ:** preview chạy theo `requestAnimationFrame`; theo dõi chạy ở ~12 khung/giây, độ phân giải 640 px.
- **Theo dõi cục bộ:** Shi–Tomasi trên lưới; Lucas–Kanade pyramid 3 mức, cửa sổ 7×7, 15 vòng lặp; ước lượng similarity (xoay, tỷ lệ, tịnh tiến) bằng RANSAC (2 điểm, 150 lần thử, tất định) rồi tinh chỉnh bình phương tối thiểu trên inlier (ngưỡng 1,5 px).
- **Chuỗi tích lũy:** `C_t` là biến đổi từ khung gốc của chuỗi tới khung t. Điểm được bổ sung khi số lượng giảm dưới 60%.
- **OCR bất đồng bộ:** khóa gửi mỗi 2 giây khi bình thường, gửi ngay khi cần tái bắt; **tối đa một yêu cầu đang bay**; timeout 120 giây; lỗi mạng giải phóng slot.
- **Bù trễ:** kết quả của khung a hiển thị ở khung b bằng `C_b ∘ C_a⁻¹`.
- **Mất theo dõi:** điểm đặc trưng quá ít, không đủ inlier (tỷ lệ < 0,5), hoặc bước tỷ lệ bất thường (|log s| > 0,15). Khi mất: khởi động lại chuỗi từ khung hiện tại, loại kết quả đang bay thuộc chuỗi cũ, và yêu cầu OCR ngay.
- **Lịch sử:** giữ 300 khung. Track giữ khung neo của lần khớp cuối; track có khung neo đã hết hạn sẽ được gỡ (đã sửa lỗi, có test hồi quy).

## 6. Temporal Fusion
- Mỗi kết quả OCR được đưa về khung hiện tại, rồi ghép với track đang có theo IoU bounding box (ngưỡng 0,3). Ghép tham lam theo thứ tự detection: mỗi detection chọn track có IoU cao nhất chưa được dùng.
- Track khớp: cập nhật vị trí và bỏ phiếu cho văn bản. Văn bản hiển thị là văn bản có số phiếu cao nhất.
- Detection không khớp tạo track mới. Track không khớp quá 3 kết quả liên tiếp (tức bị bỏ sót lần thứ 4) bị gỡ.
- Trạng thái thuộc chuỗi theo dõi: khi chuỗi khởi động lại, mọi track bị xóa, nên không rò giữa các mục tiêu khác nhau.
- Giới hạn: bỏ phiếu đơn giản; lỗi OCR có hệ thống không được sửa.

## 7. Kết quả thực nghiệm
Chi tiết và nguồn: `results/SUMMARY.md`.

**OCR (nhãn UNVERIFIED):**

| Bộ | Ảnh | Raw CER | Chuẩn hóa (`nfkc_ws_han_s2t`) |
|---|---|---|---|
| test-set (gốc + biến thể) | 90 | 33,07% | 30,28% |
| hoành phi chụp thực tế | 13 | 58,82% | 52,94% |
| real-images (không nhãn) | 10 | không tính | không tính |

Phân loại thao tác sửa trên test-set (4 423): thay thế 54,9%, xóa 41,4%, chèn 3,6%.

**Độ trễ GPU (Tesla T4, 20 lượt đo/cỡ, sau 2 lượt warm-up, tuần tự):**

| Cạnh dài | server_ms p50 | server_ms p95 | request_total p50 | request_total p95 |
|---|---|---|---|---|
| 480 | 75,1 | 75,7 | 736,0 | 1 172,4 |
| 640 | 98,8 | 110,0 | 858,5 | 1 148,1 |
| 800 | 106,8 | 152,5 | 880,5 | 1 340,9 |
| 1024 (phóng to) | 143,0 | 208,7 | 1 415,9 | 1 739,3 |
| 1280 (phóng to) | 218,4 | 228,0 | 1 625,5 | 1 953,9 |

Ba đại lượng tách riêng: `inference_ms` (chỉ suy luận), `server_ms` (server báo), `request_total_ms` (client đo từ gửi đến đọc xong). `client_overhead_ms = request_total − server_ms` gồm mạng, tunnel, mã hóa và phân tích JSON; không phải độ trễ mạng riêng. Cold start: `init_ms` 3 319, `first_inference_ms` 688.

**Theo dõi Live AR (SYNTHETIC — chuỗi tổng hợp từ ảnh thật, ground truth biến đổi chính xác; không phải accuracy video thật):**

| Biến thể | Sai số tâm TB (px) — khung có kết quả | Khung IoU≥0,5 (trên 300) |
|---|---|---|
| Baseline tĩnh (không theo dõi) | 38,5 | 240/300 (80,0%) |
| Theo dõi không bù trễ | 11,9 | 277/300 (92,3%) |
| Theo dõi đầy đủ (detector chính xác) | 0,04 | 277/300 (92,3%) |
| Theo dõi đầy đủ (detector nhiễu 3 px) | 0,95 | 277/300 (92,3%) |

- Mẫu số và xử lý khung mất: xem `results/SUMMARY.md` mục 7. Với theo dõi đầy đủ, mọi khung có kết quả đều có IoU ≥ 0,5 (277/277); 92,3% là độ phủ.
- Hiển thị kết quả mới sau mất theo dõi: 7 khung (baseline 28).
- Jitter (cảnh tĩnh, nhiễu ±3 mức xám): 0,001 px — chỉ của thuật toán.
- Hợp nhất văn bản với 30% lần OCR trả sai: 100% khung đúng (bỏ phiếu) so với 67,9% (kết quả mới nhất).
- Thời gian mỗi khung theo dõi (Node.js, CPU): TB 8,7 ms, p95 13,1 ms — không phải FPS trình duyệt.
- Tái lập: lần chạy lại sau sửa lỗi (`…T1237`) cho cùng số liệu với lần gốc (`…T1219`).

## 8. Xác nhận của Human Reviewer (human attestation — không do agent chạy)

| Đợt | Nội dung | Kết quả | Môi trường |
|---|---|---|---|
| R2 | Kiểm camera snapshot và tải ảnh: kết nối GPU 4/4, OCR ảnh tĩnh 6/6, camera vật lý và snapshot AR 9/9, tính năng bổ sung 6/6, xử lý lỗi 3/3 | 28/28 PASS | Không ghi |
| R3 | Live AR: chế độ 1, preview liên tục 2, OCR ban đầu và căn polygon 3, tịnh tiến 4, xoay 5, tỷ lệ 6, neo chữ và phiên âm 7, phát hiện mất 8, tái bắt 9, ổn định 10, viewport dọc 11, gương 12, hồi quy snapshot 13, dừng camera 14 | 13/13 PASS áp dụng (mục 12 gương: N/A) | ThinkPad L14 Gen 6 · Windows 11 26H2 · Edge 159.0.4402.55 · camera tích hợp 1920×1080 · localhost · GPU Tesla T4 (Kaggle) |

Ghi chú: mục gương (R3 #12) được đánh dấu **N/A — ngoài phạm vi đóng băng** theo quyết định người phụ trách; Live AR dùng camera sau. Số đo tay 811/777/1100/900/800 ms là sơ bộ, không phải benchmark.

**Artifact thực sự lưu trong repo** (khác với xác nhận của người): `docs/img/camera_gpu_landscape.png` và `camera_gpu_portrait.png` (snapshot GPU); ảnh `fake_*.png` là MOCK; `results/evidence/…` (R1); các file kết quả trong `results/`. **Không có** video hay ảnh chụp Live AR trong repo.

## 9. Hạn chế (tóm tắt — chi tiết trong `docs/LIMITATIONS.md`)
- Nhãn chưa được xác minh (UNVERIFIED). CER chỉ tham khảo; không so với 27,52% lịch sử.
- Nhận dạng: thay thế ký tự và xóa ký tự chiếm phần lớn lỗi; bố cục nhiều cột đọc sai thứ tự.
- Phiên âm là tỷ lệ tra được, không phải độ chính xác; âm đầu Unihan có thể là âm thuần Việt.
- Live AR là theo dõi cục bộ, không phải nhận dạng thời gian thực; đánh giá theo dõi chỉ trên chuỗi tổng hợp.
- Không có clip video thật, không đo accuracy trên video thật, không đo jitter camera thật.
- Agent không tự chạy trình duyệt hay camera; mọi kết quả giao diện là xác nhận của người.
- GPU qua tunnel tạm thời; xác minh thiết bị bằng heuristic, không có log nvidia-smi nguyên văn.
- Snapshot đã kiểm hai bố cục viewport, một tỷ lệ khung hình.

## 10. Hạng mục hoãn
Đánh giá trên ít nhất ba clip video thật (T5); mở rộng thí nghiệm robustness theo dõi; tối ưu độ phân giải OCR giữa độ chính xác và độ trễ; cải thiện thuật toán sắp thứ tự cho bố cục nhiều cột; từ điển phiên âm (đa âm, chữ Nôm, kiểm chứng); nắn phối cảnh; mô hình chuyên Hán-Nôm; fine-tune OCR; triển khai di động; AR nâng cao và tái dựng 3D.

## 11. Tái lập
Yêu cầu: Python 3.13 (venv), Node.js 24, Windows hoặc Linux. Backend GPU cần NVIDIA GPU, driver và CUDA tương thích, và `paddlepaddle-gpu` đúng phiên bản.

```bash
# Backend (offline, FakeBackend)
python -m venv .venv && .venv/Scripts/python -m pip install -r server/requirements-dev.txt
.venv/Scripts/python -m server.build_unihan          # cần Unihan.zip hoặc mạng
NOMAR_OCR_BACKEND=fake .venv/Scripts/python -m uvicorn server.app:app --port 8000
.venv/Scripts/python -m pytest -q                    # 85 test

# Backend GPU: chạy server/colab_launcher.ipynb trên Kaggle/Colab (xem docs/R1_GPU_CHECKLIST.md)

# Frontend
cd web && npm install
npm run lint && npm run build && npm test            # 34 test thư viện

# Đánh giá
.venv/Scripts/python -m eval.run_eval --api <URL> --labels data/test-set/Label.txt --images data/test-set --include-synths --out results/
.venv/Scripts/python -m eval.latency_sweep --api <URL> --image data/nom/hoanh_phi/tnvnpf-ct-004.jpg --runs 20 --out results/
.venv/Scripts/python -m eval.tracking_prepare        # tạo cache xám (không commit)
cd web && node scripts/eval_tracking.mjs             # SYNTHETIC
```

Lưu ý tái lập: `<URL>` là tunnel tạm, không ghi vào repo. Cache `results/tracking/_cache/` và `server/data/unihan_vi.json` không commit; tái tạo bằng các lệnh trên.

## 12. Trạng thái nghiệm thu cuối

| Hạng mục | Trạng thái |
|---|---|
| **P0 Snapshot MVP acceptance** | **PASS** (`docs/MVP_GATE.md`) |
| **P1 Live AR functional acceptance** | **PASS** trong phạm vi đóng băng (`docs/LIVE_AR_GATE.md`, mục 1) |
| **P1 T5 research evaluation completeness** | **NOT_RUN / DEFERRED** (clip video thật, accuracy trên video thật); thu hẹp phạm vi có chủ đích |
| Nhóm A/B/C | Không phải tác vụ đặt tên; các phát hiện kỹ thuật cụ thể đã được xử lý; không còn là điều kiện gate |
| Kiểm thử tự động | 85 Python · 34 frontend · lint OK · build OK · 0 lỗ hổng npm |
