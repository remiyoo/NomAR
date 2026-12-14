# AGENT_LOG — nhật ký task

Mỗi mục theo mẫu trong `AGENTS.md` mục 12. Agent: GitHub Copilot (đơn lẻ).

---

## Phase 0 — Audit repo (14/12/2026)

- Status: **VERIFIED** (audit/build); GPU **BLOCKED**; camera **NOT_RUN**
- Files changed: `docs/REPO_MAP.md` (mới), `docs/TASK_STATUS.md` (mới), `docs/AGENT_LOG.md` (mới). Không sửa code, không đụng `data/`.
- Commands run:
  - `git status --short`, `git log --oneline`, `git branch -a`
  - `python -I` dump các cell của `server/nom_ar_demo.ipynb`, `server/paddle.ipynb`
  - `cd web && npm install && npm run build`
  - `C:\Users\ledoa\miniconda3\python.exe -m venv .venv`; `.venv\Scripts\python.exe -m pip install fastapi uvicorn python-multipart requests pillow numpy pytest httpx opencc-python-reimplemented`
  - `pip install --dry-run paddleocr` (chỉ resolve, không cài)
  - `nvidia-smi` → `command not found`; `Get-CimInstance Win32_VideoController` → Intel(R) Arc(TM) 140T GPU
  - `find . -type f -size +5M` → không có kết quả
- Tests/build: `npm run build` OK (vite v8.3.8, 16 modules). `npm audit` báo 2 vulnerabilities (1 low, 1 critical), chưa xử lý. Chưa có test Python.
- Manual verification: không.
- Evidence paths: `docs/REPO_MAP.md`.
- Limitations/blockers: xem `docs/REPO_MAP.md` mục 8 (B1 GPU, B2 camera, B3 không có phien_am/Unihan, B4 paddleocr 3.8.0 chưa xác minh API, B5 nhãn UNVERIFIED).
- Commit: chưa commit.
- Ghi chú sai lệch đã sửa trong lúc audit: ban đầu nghi `data/nom/label.csv` hỏng dòng cuối; thực tế file chỉ thiếu newline cuối và cả 13 ảnh đều có mặt.

---

## T1 — Server thành module, FakeBackend, test (14/12/2026)

- Status: **MOCK** cho luồng API (FakeBackend); test offline **VERIFIED** (55 pass). PaddleBackend: chạy thật trên **CPU local** để kiểm API — **không phải bằng chứng GPU**; GPU smoke test **NOT_RUN / BLOCKED (R1)**.
- Files created: `server/__init__.py`, `ordering.py`, `phien_am_service.py`, `build_unihan.py`, `phien_am_overrides.tsv`, `ocr_backend.py`, `app.py`, `requirements-dev.txt`, `server/tests/{test_ordering,test_phien_am,test_api,test_paddle_backend_stub}.py`, `pytest.ini`, `docs/API.md`.
- Files modified: `server/requirements.txt` (bỏ `paddleocr`/`requests`, thêm `opencc-python-reimplemented`; paddle sẽ do launcher cài theo runtime), `.gitignore` (thêm `server/data/`, `.venv*/`, `.pytest_cache/`).
- Không sửa: notebook gốc, `data/`, `synth_images.py`, `requirements.txt` gốc. Logic được sao chép sang module mới.
- Commands run:
  - `.venv\Scripts\python.exe -m pytest -q server/tests` → `55 passed, 1 warning` (warning: starlette TestClient khuyên dùng httpx2).
  - `.venv\Scripts\python.exe -m server.build_unihan --zip <Unihan.zip tải từ unicode.org>` → 8306 chữ, Unicode 18.0.0 (file nằm ngoài Git: `server/data/unihan_vi.json`).
  - `uvicorn server.app:app --port 8011` với `NOMAR_OCR_BACKEND=fake`; `curl /health`, `/info`, `/ocr` trên `web/src/assets/hoành phi.jpeg` → 200, `image_width=442`, `image_height=694`, `mock=true`, text `2026饮河思源NOMAR-FAKE`, phiên âm `2026 ẩm hà tư nguồn NOMAR-FAKE`, coverage 1.0. Server đã tắt sau test.
  - Spike API Paddle (venv riêng `.venv-paddle-cpu`, **CPU**, Windows, Python 3.13.11, paddlepaddle 3.3.1, paddleocr 3.8.0): `PaddleOCR(..., device='cpu', enable_mkldnn=False)` chạy được; `predict()[0]` có `rec_texts/rec_scores/rec_polys`; `rec_polys` là mảng int16 trong tọa độ ảnh đầu vào (5 khung trên ảnh 442×694, mọi điểm nằm trong ảnh). Predict ≈ 6.7–7.4 s/lần trên CPU máy này (Intel; **không** dùng làm số benchmark, khác môi trường mọi số trong plan).
- Phát hiện quan trọng:
  1. PaddleOCR 3.8.0 khi `device='gpu:0'` mà build không có CUDA chỉ **in cảnh báo** "The specified device (GPU) is not available! Switching to CPU instead." rồi chạy CPU — đây đúng là fallback im lặng bị cấm. `PaddleBackend` chặn trước bằng `paddle.is_compiled_with_cuda()` + `paddle.device.cuda.device_count()` và sau suy luận bằng bằng chứng nvidia-smi/bộ nhớ GPU; không đạt → `RuntimeError`.
  2. Với paddlepaddle 3.3.1 CPU, nếu không truyền `enable_mkldnn=False` thì suy luận lỗi `NotImplementedError ... onednn_instruction.cc:118` (xảy ra khi yêu cầu `gpu:0` mà vẫn rơi về CPU). Vì vậy cấu hình CPU luôn truyền `enable_mkldnn=False`; cấu hình GPU không truyền.
  3. Unihan `kVietnamese`: 8306 chữ, 138 chữ có nhiều âm (lấy âm đầu); **không có 北** (bổ sung qua `phien_am_overrides.tsv`: 北→bắc, nguồn "trao đổi nhóm" trong plan, chưa người kiểm); 源→nguồn (giới hạn đã biết).
  4. Thứ tự đọc trên ảnh thật `hoành phi.jpeg` cho `德流佛教越南通北極光` từ khung thô `南越教佛, 流, 光, 德, 極北通`: quy tắc sắp thứ tự hiện hữu (giữ nguyên theo AGENTS.md §1) không xử lý được bố cục hoành phi nhiều cột/khung — ghi vào `docs/LIMITATIONS.md` ở T8; chưa tự đổi quy tắc.
- Thay đổi hợp đồng API (additive, đã ghi `docs/API.md`): thêm `/info`, `image_width/height`, `phien_am_coverage`, `server_ms`, `inference_ms`, `time_unit`, `backend`, `mock`, `la_han`; giữ `latency_ms`, `cx/cy/doc`, `doc_text`. Thay đổi hành vi: khung ngang Latin/số không còn bị đảo chuỗi (theo plan T1); `score` có thể là `null` (FakeBackend).
- Manual verification: không (không có trình duyệt/camera).
- Limitations/blockers: PaddleBackend chưa chạy trên GPU (B1, cần R1). Cách xác minh GPU trong container Colab (nvidia-smi có thể không liệt kê PID) mới là heuristic: dùng thêm delta bộ nhớ GPU ≥ 200 MiB; nếu sai trên runtime thật phải chỉnh và ghi lại. `NOMAR_SKIP_DEVICE_CHECK=1` là lối thoát có chủ ý và `/info` vẫn báo `unverified`.
- Commit: chưa commit (chưa được yêu cầu).

---

## T2 — Launcher Colab/Kaggle GPU (14/12/2026)

- Status: **NOT_RUN** (chưa chạy trên runtime GPU) / **BLOCKED (R1)** cho bằng chứng GPU. Notebook đã kiểm cú pháp từng cell; logic chọn wheel đã kiểm với index chính thức.
- Files created: `server/colab_launcher.ipynb` (16 cell: cấu hình → sparse clone → cổng `nvidia-smi` → chọn wheel → cài → kiểm Paddle/CUDA → Unihan → smoke test backend → uvicorn nền → test localhost → cloudflared → test public → gói bằng chứng → dừng), `server/smoke_test.py`, `server/tests/test_smoke_test.py`, `docs/R1_GPU_CHECKLIST.md`.
- Commands run:
  - `python gen_launcher.py server/colab_launcher.ipynb` (script sinh nằm ngoài repo) + `ast.parse` mọi cell code → OK.
  - Truy vấn index chính thức `https://www.paddlepaddle.org.cn/packages/stable/{cu118,cu126,cu129,cu130}/paddlepaddle-gpu/` ngày 14/12/2026: `paddlepaddle_gpu-3.3.1` có cho cp310–cp313 `linux_x86_64` ở cả 4 tag (cu129/cu130 còn có 3.4.0). Wheel cu126 cp312 ≈ 2 GB.
  - `pytest -q server/tests` → 57 passed (gồm smoke_test với FakeBackend → `status: MOCK`; smoke_test với `paddle+gpu:0` trên máy không có Paddle/GPU → lỗi, không ghi file).
- Quyết định kỹ thuật:
  - Chọn tag CUDA = tag cao nhất có CUDA ≤ "CUDA Version" của driver trong `nvidia-smi`; kiểm wheel tồn tại trên index trước khi cài; có thể ép bằng `PADDLE_CUDA_TAG`. Ghim `paddlepaddle-gpu==3.3.1` + `paddleocr==3.8.0` (cặp đã kiểm API trên CPU). **Cặp GPU này chưa được chạy.**
  - Cài bằng `-i <index paddle>` trước; nếu thất bại thì thử thêm `--extra-index-url https://pypi.org/simple` (chưa xác định được offline việc index Paddle có phân giải hết phụ thuộc hay không; cả hai lần thử đều được in log).
  - Smoke test chạy trong tiến trình riêng **trước** khi bật uvicorn (tránh hai bản model cùng chiếm VRAM) rồi kiểm lại bằng `/info` + `/ocr` qua localhost và URL công khai. File bằng chứng không chứa URL tunnel.
  - Mọi cell kiểm tra dùng `BLOCKED: ...` (RuntimeError) để dừng; không có đường fallback CPU trừ khi người dùng đổi `DEVICE="cpu"` (gắn `CPU_FALLBACK`).
- Việc dọn dẹp: lệnh `pip install --dry-run` thử resolve wheel 2 GB không để lại file lớn trong pip cache (kiểm bằng `find -size +100M -mmin -90`).
- Blockers/limitations:
  1. **Nhánh phải được push** lên GitHub để notebook sparse-clone được (agent không push). Nếu không muốn push, cần cách khác (Drive/zip) — chưa triển khai.
  2. Chưa biết phiên bản Python/driver của runtime Colab/Kaggle hiện tại; Kaggle P100 (sm_60) chưa chắc được wheel CUDA mới hỗ trợ — chưa kiểm.
  3. Heuristic xác minh GPU trong container (PID có thể không hiện trong nvidia-smi) mới chỉ được kiểm bằng test stub.
- Commit: chưa commit.

---

## T3 — Web camera AR + upload (14/12/2026)

- Status: code **DONE**; build/lint/unit **VERIFIED**; chạy UI trong trình duyệt **NOT_RUN**; camera thật **NOT_RUN** (chờ R2, `docs/R2_CAMERA_CHECKLIST.md`). M2 chưa đạt.
- Files: sửa `web/src/App.jsx`, `App.css`, `package.json` (script `test`), `web/.gitignore` (`.env`); mới `web/src/ResultView.jsx`, `web/src/lib/{api,camera,geometry}.js` + 3 file `*.test.js`, `web/.env.example`, `docs/R2_CAMERA_CHECKLIST.md`.
- Thiết kế: frame đã chụp (chính blob gửi `/ocr`) và polygon được vẽ trong một SVG có `viewBox = image_width×image_height` do server báo → khớp theo cấu trúc dù CSS/object-fit/letterbox; overlay chỉ hiện khi `result.frameId === frame.id`. Camera: `getUserMedia`, bật/tắt, `MediaStreamTrack.stop()` khi tắt/unmount/pagehide, xử lý lỗi quyền/secure context/không có camera/bận, camera trước xem trước lật gương nhưng ảnh gửi và overlay không lật, `<input capture>` fallback, upload giữ nguyên, một request tại một thời điểm (có Hủy, timeout 120 s), cạnh dài 640/960/1280/gốc, ẩn khung không-Hán, hiện phiên âm/coverage, `server_ms/request_total_ms/client_overhead_ms` (không gọi là network), banner MOCK, xuất JSON không chứa URL, `VITE_DEFAULT_API_URL`.
- Commands: `npm run lint` sạch; `npm run build` OK; `npm test` → 20 pass (node:test, không thêm dependency).
- Runtime: server fake (:8000) và Vite (:5173) trả HTTP 200. Công cụ tự động hóa trình duyệt bị treo/bị người dùng ngắt ở phiên trước → **bỏ phương pháp này**, không có ảnh chụp/kết quả UI nào được ghi nhận. Không bịa kết quả runtime.
- Limitations: chưa kiểm overlay ở 2 tỷ lệ, chưa kiểm camera/mirror/orientation trên thiết bị thật; điện thoại qua `http://IP-LAN` bị chặn camera (cần HTTPS).
- Commit: xem mục checkpoint bên dưới.
