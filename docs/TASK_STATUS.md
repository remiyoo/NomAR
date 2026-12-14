# TASK_STATUS — checkpoint cuối (authoritative, 14/12/2026)

Đây là checkpoint **duy nhất có hiệu lực**. Các checkpoint trước được giữ nguyên trong `docs/AGENT_LOG.md` như lịch sử và không còn hiệu lực.

Trạng thái dự án: **hoàn thiện, đóng băng tính năng** (theo quyết định của Human Reviewer). Không phát triển thêm tính năng hay kiến trúc mới.

## Ba trạng thái tách riêng

| Hạng mục | Trạng thái |
|---|---|
| **P0 Snapshot MVP acceptance** | **PASS** — `docs/MVP_GATE.md` |
| **P1 Live AR functional acceptance** | **PASS** (trong phạm vi đóng băng) — `docs/LIVE_AR_GATE.md`, mục 1 |
| **P1 T5 research evaluation completeness** | **NOT_RUN / DEFERRED** — thu hẹp phạm vi có chủ đích (`docs/LIVE_AR_GATE.md`, mục 2) |

## Bảng nhiệm vụ (kết thúc)

| Task | Mức | Trạng thái | Bằng chứng |
|---|---|---|---|
| Phase 0 — audit repo | — | DONE | `docs/REPO_MAP.md` |
| T1 — server module, FakeBackend, test | P0 | DONE | 85 test Python; `server/` |
| T2 — launcher Colab/Kaggle GPU | P0 | DONE; chạy trên Kaggle | `server/colab_launcher.ipynb`, `docs/R1_VERIFICATION.md` |
| T3 — web camera AR và upload | P0 | DONE | `web/`; `docs/R2_CAMERA_CHECKLIST.md` (28/28) |
| T4 — bộ đánh giá OCR | P0 | DONE (nhãn UNVERIFIED) | `results/eval_gpu/`, `eval/` |
| T5 — video/tracking | P1 | Theo dõi Live AR thực hiện; clip video thật **NOT_RUN / DEFERRED** | `results/tracking/` (SYNTHETIC); `docs/R3_LIVE_AR_CHECKLIST.md` (13/13 áp dụng; gương N/A) |
| T6 — benchmark GPU | P0 | DONE (20 lượt/cỡ) | `results/bench_gpu/` |
| T7 — SUMMARY | P0 | DONE | `results/SUMMARY.md` |
| T8 — tài liệu, dọn repo | P0 | DONE | README, `docs/*` |
| T9 — đề cương slide, QA | P0 | DONE | `docs/slides_outline.md`, `docs/QA.md`, `docs/FINAL_REPORT.md` |
| S1 — spike PaddleOCR CPU local | P1 | Không làm (hoãn) | — |
| Kim Hán Nôm, fine-tune, rectification, mobile, 3D | P1 | Không làm (hoãn) | `docs/LIMITATIONS.md` (mục "Hạng mục hoãn") |

## Xác nhận của người phụ trách (human attestation — không do agent chạy)
- **R1 (GPU):** artifact trong repo đã kiểm (`results/evidence/…`) + live `/health`, `/info`, `/ocr` (PASS).
- **R2 (snapshot camera, 28/28):** HUMAN_VERIFIED_PASS. Môi trường R2 không ghi.
- **R3 (Live AR, 13/13 áp dụng):** HUMAN_VERIFIED_PASS; mục gương N/A ngoài phạm vi. Môi trường: ThinkPad L14 Gen 6 · Windows 11 26H2 · Edge 159.0.4402.55 · camera tích hợp 1920×1080 · localhost · GPU Kaggle Tesla T4. Mục 12 (gương) cần xác nhận phạm vi (Live dùng camera sau).

## Kiểm tra hoàn thiện (14/12/2026)
- Python: 85 passed (`pytest -q`).
- Frontend thư viện: 34 passed (`npm test`).
- `npm run lint`: exit 0. `npm run build`: OK. `npm audit`: 0 vulnerabilities.
- Hồi quy: sửa lỗi overlay track hết hạn; có test hồi quy (lỗi 79 px trước sửa).
- Quét hostname tunnel và mẫu secret trên mọi file theo dõi và mới: không có kết quả.

## Git
- Nhánh `demo`. Commit nền đã push: `07a09d1f` (`origin/demo`). Commit cục bộ chưa push: `2d87858b`, `17f94525`, và commit hoàn thiện (xem `git log -1`).
- Tag cục bộ `snapshot-baseline-v1` → `2d87858b` (trạng thái snapshot trước Live AR). Không push.
- `AGENTS.md` và `plan.md` chưa theo dõi, không đưa vào commit (theo yêu cầu).
- `main` không thay đổi; không merge.

## Hạng mục chờ người phụ trách (không thuộc agent)
1. Push commit hoàn thiện lên `origin/demo`: **đã được ủy quyền** và thực hiện ở bước bàn giao (không force, không merge `main`).
2. (Đã đóng) Mục 12 gương trong R3 được đánh dấu N/A.
3. Tùy chọn: ghi môi trường R2 và bổ sung ảnh chụp live nếu có (không bắt buộc cho gate).
4. Quyết định về clip video thật (plan T5 yêu cầu ≥3) — hoãn theo phạm vi hiện tại.
5. Ngày 17/12 trước 18:00: đóng băng; thời điểm này chỉ sửa lỗi nghiêm trọng nếu có.
