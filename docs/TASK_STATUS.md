# TASK_STATUS — checkpoint điều phối

Cập nhật lần cuối: 14/12/2026 (phiên 15/12 UTC) · commit `07a09d1f` đã push `origin/demo` · T4–T9 + bằng chứng: commit local (chưa push) — xem AGENT_LOG.

## Bảng trạng thái

| Task | Mức | Trạng thái | Ghi chú |
|---|---|---|---|
| Phase 0 audit | — | **DONE** (VERIFIED) | `docs/REPO_MAP.md`; web build OK; venv OK; không GPU NVIDIA local |
| T1 server module + FakeBackend + test | P0 | **DONE (offline/MOCK)** | 55 test xanh; PaddleBackend GPU smoke `NOT_RUN`/BLOCKED (R1) |
| T2 launcher Colab/Kaggle GPU | P0 | **DONE (soạn xong) / NOT_RUN** | cần R1 chạy; xem `docs/R1_GPU_CHECKLIST.md`; cần push nhánh |
| T3 web camera AR + upload | P0 | **DONE (code); người xác nhận 28/28** | thiếu bằng chứng hình ảnh/video trong repo (M2 PARTIAL) |
| T4 eval | P0 | **DONE (GPU run, UNVERIFIED)** | raw CER 33,07% (90 ảnh); hoành phi 58,82% (13); 10 ảnh không nhãn; `results/eval_gpu/` |
| T6 GPU latency benchmark | P0 | **DONE (GPU, 20 lượt/cỡ)** | `results/bench_gpu/`; xem SUMMARY 2.1 |
| T7 SUMMARY | P0 | **DONE** | `results/SUMMARY.md`; cập nhật khi có số GPU/CER thật |
| T8 tài liệu + dọn repo | P0 | **DONE (viết xong)** | README, METRICS, LIMITATIONS, DEMO_RUNBOOK; rà lại secret/file lớn trước release |
| T9 slide outline + QA | P0 | **DONE (khung)** | các ô số điền sau khi có bằng chứng |
| T5 video/tracking, S1, Kim Hán Nôm | P1 | NOT_RUN | chỉ sau khi P0 đạt |

## Gate cần người phụ trách

| Gate | Trạng thái | Việc cần |
|---|---|---|
| R1 GPU | **PASS** (Kaggle, 2×Tesla T4; có giới hạn) | `docs/R1_VERIFICATION.md`; bằng chứng `results/evidence/r1_kaggle_tesla_t4_20261214/` |
| R2 Camera | **HUMAN_VERIFIED_PASS** (28/28, xác nhận của người) | thiếu bằng chứng hình ảnh/video trong repo; chưa ghi nhận 2 tỷ lệ viewport (`docs/R2_CAMERA_CHECKLIST.md`) |
| R3 Nhãn | NOT_RUN | Tuỳ chuyên môn; mặc định giữ `UNVERIFIED` |
| R4 Release | NOT_RUN | Sau MVP gate |

## Checkpoint để phiên sau tiếp tục

- Đã hoàn thành: Phase 0.
- Task hiện tại: T1.
- File đã tạo/sửa: `docs/REPO_MAP.md`, `docs/TASK_STATUS.md`, `docs/AGENT_LOG.md`. Ngoài Git: `.venv/` (gitignore), `web/node_modules/` (gitignore).
- Kết quả: `npm run build` OK; `.venv` có fastapi 0.168.0, uvicorn 0.56.0, pillow 13.0.0, numpy 2.5.5, pytest 9.2.0, httpx 0.29.0, opencc-python-reimplemented. Chưa có test nào.
- Môi trường: dùng `D:\VSC_FILES\res\NomAR\.venv\Scripts\python.exe` (Python 3.13.11). Python MSYS2 trên PATH không có pip — không dùng.
- Blockers: B1–B5 trong `docs/REPO_MAP.md` mục 8.
- Hành động tiếp theo: tạo `server/ordering.py`, `phien_am_service.py`, `ocr_backend.py`, `app.py`, `server/tests/` rồi chạy `.venv/Scripts/python.exe -m pytest -q server/tests`.

## Checkpoint hiện tại (14/12/2026)

- Hoàn thành mã/tài liệu: Phase 0, T1, T2, T3, T4, T6, T7, T8, T9 (xem bảng; trạng thái bằng chứng GPU/camera/CER thật vẫn NOT_RUN/BLOCKED).
- Chưa commit: `eval/`, `results/SUMMARY.md`, `README.md`, `docs/{METRICS,LIMITATIONS,DEMO_RUNBOOK,slides_outline,QA}.md`, sửa `pytest.ini`, `server/requirements-dev.txt`, log/status. `AGENTS.md`, `plan.md` chưa theo dõi.
- Test: `pytest -q` 82 passed; `npm test` 20 pass; lint/build sạch (lần cuối 14/12/2026).
- **Việc tiếp theo (cần người):** R1 chạy `server/colab_launcher.ipynb` trên Colab GPU (nhánh `demo`, commit `07a09d1f`) → gửi `nomar_evidence.zip`; sau đó agent chạy/ghi `eval.latency_sweep` + `eval.run_eval` vào `results/` và cập nhật SUMMARY. R2 theo `docs/R2_CAMERA_CHECKLIST.md`.
- **Việc tiếp theo (agent, khi có bằng chứng):** cập nhật SUMMARY/slides/QA; MVP gate; rà repo lần cuối; commit.
- P1 (T5, S1, Kim Hán Nôm): chưa làm, chỉ sau khi P0 đạt.

## Trạng thái gate MVP (14/12/2026)
**CHƯA ĐẠT** — chi tiết `docs/MVP_GATE.md`. Việc còn lại:
1. Human Reviewer cung cấp ảnh/video bước chụp → overlay (lưu vào `docs/img/`), và ghi nhận 2 tỷ lệ viewport + thiết bị/trình duyệt → M2 lên PASS.
2. Sau đó: rà repo, commit cuối, chờ quyết định push (chưa được phép push commit mới).
3. Ngày 17/12: chỉ sửa lỗi P0, đóng băng trước 18:00.
P1 (T5, S1, Kim Hán Nôm, tinh chỉnh/rectification): chưa làm.

## Checkpoint — 14/12/2026 (P0 đóng, P1 T5 triển khai)

| Task | Mức | Trạng thái |
|---|---|---|
| P0 snapshot MVP gate | P0 | **ĐÓNG** theo `docs/MVP_GATE.md` (M2 PASS: 28/28 + ảnh GPU); còn mở: xác nhận nhóm sửa lỗi kiểm toán **A/B/C** (chưa có định nghĩa) |
| Baseline snapshot | — | Giữ tag cục bộ `snapshot-baseline-v1` (không push) |
| T5 Live AR — theo dõi cục bộ, bù trễ, mất/tái bắt, fusion | P1 | Triển khai + kiểm thử tự động (33 frontend, 85 Python); đánh giá tổng hợp (SYNTHETIC) trong `results/tracking/` |
| T5 — đo trên camera vật lý + GPU | P1 | **HUMAN_PENDING** (R3, `docs/R3_LIVE_AR_CHECKLIST.md`) |
| T5 — clip video thật ≥3 và accuracy trên dữ liệu thật (plan T5 "Xong khi") | P1 | **NOT_RUN** |
| Temporal fusion | P1 | Triển khai + đo tổng hợp (100% vs 67,9% khung đúng ở OCR sai 30%) |
| Jitter | P1 | Đo trên cảnh tĩnh + nhiễu giả lập (0,001 px); camera thật chưa đo |
| S1, Kim Hán Nôm, fine-tune, rectification | P1 | Chưa làm |

Việc cần người phụ trách:
1. Cung cấp định nghĩa / danh sách nhóm sửa lỗi kiểm toán **A, B, C** (hiện không có trong repo).
2. Human Reviewer chạy `docs/R3_LIVE_AR_CHECKLIST.md` trên thiết bị có camera sau và GPU; gửi ảnh nếu có.
3. Quyết định về clip video thật (plan T5 yêu cầu ≥3) và có/không kiểm accuracy trên dữ liệu thật.
4. Quyết định push: commit cục bộ mới **chưa** được push; chưa merge vào `main`.
