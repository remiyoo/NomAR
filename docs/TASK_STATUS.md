# TASK_STATUS — checkpoint điều phối

Cập nhật lần cuối: 14/12/2026 · HEAD `c931fac7` (nhánh `demo`) · commit checkpoint trên `demo` (xem AGENT_LOG).

## Bảng trạng thái

| Task | Mức | Trạng thái | Ghi chú |
|---|---|---|---|
| Phase 0 audit | — | **DONE** (VERIFIED) | `docs/REPO_MAP.md`; web build OK; venv OK; không GPU NVIDIA local |
| T1 server module + FakeBackend + test | P0 | **DONE (offline/MOCK)** | 55 test xanh; PaddleBackend GPU smoke `NOT_RUN`/BLOCKED (R1) |
| T2 launcher Colab/Kaggle GPU | P0 | **DONE (soạn xong) / NOT_RUN** | cần R1 chạy; xem `docs/R1_GPU_CHECKLIST.md`; cần push nhánh |
| T3 web camera AR + upload | P0 | **DONE (code) / runtime NOT_RUN** | lint/build/20 test xanh; UI chưa chạy trong trình duyệt; camera thật chờ R2 (`docs/R2_CAMERA_CHECKLIST.md`) |
| T4 eval | P0 | IN_PROGRESS | tiếp theo |
| T6 GPU latency benchmark | P0 | NOT_RUN | cần R1 |
| T7 SUMMARY | P0 | NOT_RUN | |
| T8 tài liệu + dọn repo | P0 | NOT_RUN | |
| T9 slide outline + QA | P0 | NOT_RUN | |
| T5 video/tracking, S1, Kim Hán Nôm | P1 | NOT_RUN | chỉ sau khi P0 đạt |

## Gate cần người phụ trách

| Gate | Trạng thái | Việc cần |
|---|---|---|
| R1 GPU | **BLOCKED** (local chỉ có Intel Arc; `nvidia-smi` không có) | Phiên Colab/Kaggle GPU chạy `server/colab_launcher.ipynb` (agent sẽ tạo ở T2) |
| R2 Camera | NOT_RUN | Thiết bị/browser thật theo checklist (agent chuẩn bị ở T3) |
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
