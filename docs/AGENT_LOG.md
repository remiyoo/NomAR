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

---

## Checkpoint commit (14/12/2026)

- Commit `07a09d1f91de402859907a3d094c55f65578d039` trên `demo`, đã push `origin/demo` theo ủy quyền của người dùng (chỉ `demo`, không merge `main`). Gồm server/, launcher, web/, docs/ (đến T3). `AGENTS.md`, `plan.md` chưa được thêm vào Git.
- Rà trước commit: không secret/URL tunnel thật (chỉ placeholder `xxxx.trycloudflare.com`), không file >40 KB, không thay đổi `data/`, `.venv*`/`node_modules`/`server/data` bị gitignore. Kiểm: pytest 57 pass, npm test 20 pass, lint sạch.

---

## T4 — Bộ đánh giá `eval/` (14/12/2026)

- Status: code **DONE**; chạy với FakeBackend = **MOCK**; chưa có kết quả PaddleBackend (**NOT_RUN**, cần backend thật/R1).
- Files mới: `eval/{__init__,normalize,cer,labels,client,run_eval}.py`, `eval/data_templates/labels.template.csv`, `eval/requirements.txt`, `eval/tests/{test_cer_normalize,test_labels,test_run_eval}.py`; sửa `pytest.ini` (thêm `eval/tests`).
- Hỗ trợ: `Label.txt` thật (đường dẫn + JSON `transcription/points/difficult`; biến thể `synths/` dùng GT của ảnh gốc, cùng `group`), CSV chuẩn theo template (VERIFIED chỉ giữ khi có `nguon_dap_an` và `nguoi_kiem`, nếu không hạ UNVERIFIED và ghi vào problems), adapter `data/nom/label.csv` (luôn UNVERIFIED). Lỗi nhãn/ảnh thiếu/ lỗi API được ghi vào `problems` + `error` từng dòng, không bỏ qua. Kiểm tra rò rỉ split theo group.
- CER: raw là metric chính (không chuẩn hóa); cấu hình phụ riêng `nfkc_ws`, `nfkc_ws_han`, `nfkc_ws_han_s2t`; micro CER; GT rỗng ghi trong `eval/cer.py`; thêm `before_reversal_raw` để phân tích tác động sắp thứ tự. Báo theo `condition` và theo trạng thái nhãn. Header: SHA, dirty, thời điểm, `/info`, cấu hình chuẩn hóa, số ảnh, split.
- Commands: `pytest -q` → 82 passed (toàn repo, gồm 19 test eval). Chạy thật `python -m eval.run_eval --api http://localhost:8000 --labels data/test-set/Label.txt --include-synths --tag mock` trên FakeBackend: 90 ảnh (15 gốc + 75 biến thể), 0 lỗi, 0 vấn đề, status `MOCK`, 13374 ký tự GT; CER 100% là **vô nghĩa** (FakeBackend trả văn bản cố định). File kết quả đã xóa để không lưu số MOCK trong `results/`.
- Quan sát: `data/test-set` có đúng 1 chú thích `difficult: true`; mặc định tính cả khung difficult (`--exclude-difficult` để loại).
- Limitations: toàn bộ nhãn `test-set` và `data/nom/label.csv` là `UNVERIFIED`; chưa có bộ ảnh thực địa có nhãn VERIFIED (cần nguồn đáp án + người kiểm, R3). Con số CER 27,52% lịch sử chưa tái lập (khác phương pháp: notebook cắt dòng theo GT; `run_eval` chạy toàn ảnh qua API).
- Commit: sau checkpoint `07a09d1f`, chưa commit.

---

## T6 — GPU latency benchmark `eval/latency_sweep.py` (14/12/2026)

- Status: script **DONE** (kiểm bằng MOCK); số đo GPU **NOT_RUN / BLOCKED (R1)**.
- Files mới: `eval/latency_sweep.py`, `eval/stats.py`, `eval/tests/test_latency_sweep.py`.
- Quy tắc: cạnh dài 480/640/800/1024/1280; warm-up 2 lượt mỗi kích thước (lưu trong JSON, loại khỏi thống kê); ≥5 lượt hợp lệ (script từ chối chạy ít hơn); p95 chỉ khi ≥20 lượt (nearest-rank); median/min/max cho `server_ms`, `inference_ms`, `request_total_ms`, `client_overhead_ms` (không gọi là network); cold start lấy từ `/info` (`init_ms`, `first_inference_ms`); trạng thái theo `/info` (MOCK/GPU/CPU_FALLBACK/UNVERIFIED), mỗi cấu hình một file riêng.
- Lưu ý: ảnh nguồn trong repo đều nhỏ (≤ 860 px); các kích thước lớn hơn nguồn được phóng to và gắn `upscaled=true` (đo chi phí theo kích thước đầu vào, không thêm thông tin). Muốn số có ý nghĩa nên dùng ảnh nguồn ≥1280 px.
- Chưa tìm thấy `measure_latency.py` (chỉ có `do_latency` trong notebook) nên không "đưa vào eval/".
- Lệnh chạy khi có GPU (agent chuẩn bị cho R1): `python -m eval.latency_sweep --api <URL> --image "web/src/assets/hoành phi test.jpg" --runs 20 --out results/` và `python -m eval.run_eval --api <URL> --labels data/test-set/Label.txt --include-synths --out results/`.
- Commit: chưa commit.

---

## T7 / T8 / T9 — SUMMARY, tài liệu, slide (14/12/2026)

- Status: tài liệu **DONE**; nội dung chỉ phản ánh bằng chứng hiện có. M2 (camera), GPU, CER thật vẫn **NOT_RUN/BLOCKED** → MVP gate **chưa đạt**.
- Files mới/sửa: `results/SUMMARY.md` (T7), `README.md` (quickstart + Mermaid), `docs/{METRICS,LIMITATIONS,DEMO_RUNBOOK,slides_outline,QA}.md`, `server/requirements-dev.txt` (thêm `eval/requirements.txt`). Không tạo `Makefile` (không cần thiết trên Windows/Colab).
- SUMMARY: mọi số kèm phạm vi/trạng thái/nguồn; số lịch sử (263,44 ms; 9,4 s; 18,6 s/19,6 s; CER 27,52%) ghi rõ là lịch sử, chưa tái lập; quan sát CPU local ≈7 s ghi là `CPU_FALLBACK`, không phải benchmark; bảng "số nào nói ở đâu".
- Lệnh: `pytest -q` → 82 passed; `npm test` → 20 pass; `pip install --dry-run -r server/requirements-dev.txt` → OK. Rà secret/URL tunnel trong file mới: không có (ngoài placeholder). Đã tắt server fake (:8000) và Vite (:5173) do phiên này mở.
- Việc chưa làm, cần người phụ trách: R1 (chạy launcher GPU → rồi `eval.latency_sweep` và `eval.run_eval` trên backend thật, cập nhật SUMMARY), R2 (camera thật, ảnh bằng chứng vào `docs/img/`), R3 (nhãn), R4 (duyệt). Chưa chạy UI trong trình duyệt (công cụ tự động hóa bị ngắt ở phiên trước).
- Commit: T4–T9 chưa commit/push (ủy quyền push chỉ áp dụng cho commit `07a09d1f`).

---

## Phiên 14/12/2026 (UTC) — Xác minh R1 (GPU), chạy T4/T6 trên GPU, R2 và gate

- Người thực hiện: agent (GitHub Copilot / Claude Code); R1 và R2 do Human Reviewer thực hiện.
- Không khởi động lại, cài lại hay tắt runtime Kaggle. Không dùng công cụ tự động trình duyệt (đã bỏ từ phiên trước).

### R1 — GPU (PASS, có giới hạn)
- Bằng chứng: `results/evidence/r1_kaggle_tesla_t4_20261214/` (từ `nomar_evidence.zip`). Chi tiết và tiêu chí: `docs/R1_VERIFICATION.md`.
- Git SHA `07a09d1f` khớp commit đã push. Tesla T4 ×2, driver 580.178.04, CUDA 13.0; paddlepaddle-gpu 3.3.1, paddleocr 3.8.0.
- Kiểm live (qua URL tạm, không ghi vào file): `GET /health` 200 `{"ok":true,"backend":"paddle"}`; `GET /info` khớp bằng chứng (`mock: false`, `actual_device: gpu:0`, `device_label: GPU`); `POST /ocr` ảnh `tnvnpf-hp-001.jpg` → text `神巨测`, score 0,8748 (khớp bằng chứng), `mock: false`.
- Giới hạn: log nvidia-smi trong lúc suy luận không được lưu; xác minh thiết bị dựa trên bộ nhớ GPU/PID; `/info` không có git SHA; phiên là Kaggle.

### R2 — Human Reviewer (HUMAN_VERIFIED_PASS)
- 28/28 kiểm tra do Human Reviewer thực hiện ngày 14/12/2026 trên web local nối backend GPU. Bằng chứng là **xác nhận của người** (human attestation); không có ảnh/video thu thập; agent không tự kiểm trình duyệt hay camera.
- Chi tiết và giới hạn: `docs/R2_CAMERA_CHECKLIST.md` (mục "Kết quả R2"). Số tay 811/777/1100/900/800 ms ghi là sơ bộ, không phải benchmark.

### T4 — Đánh giá OCR trên GPU (UNVERIFIED, tham khảo)
- Lệnh (URL tạm truyền qua tham số, không lưu): `python -m eval.run_eval --api <URL> --labels data/test-set/Label.txt --images data/test-set --include-synths --tag gpu_testset --out results/eval_gpu`
  - Kết quả: 90 ảnh, 0 lỗi API, raw CER 33,07%, nfkc_ws_han_s2t 30,28%, status UNVERIFIED. File: `results/eval_gpu/eval_gpu_testset_20261214T104704.{md,json,csv}`.
- `--format nom_csv --labels data/nom/label.csv --images .` → 13 ảnh hoành phi, raw CER 58,82%. File: `results/eval_gpu/eval_gpu_hoanh_phi_20261214T104726.*`.
- Smoke trước khi chạy đủ: `results/eval_smoke/` (3 bản ghi).
- Dự đoán không nhãn: `python -m eval.predict_unlabeled --api <URL> --images data/test-set/real-images --out results/eval_gpu` → 10 ảnh, 0 lỗi, không có CER. File: `results/eval_gpu/unlabeled_predictions_20261214T104753.*`.
- Phân tích lỗi: `python -m eval.error_analysis <json> --labels ...` → `*_errors.md`. Kết quả chính: xóa 1 833 / thay thế 2 429 / chèn 161 (tổng 4 423 thao tác sửa).
- Không chỉnh sửa dữ liệu nguồn, không sửa `data/`, không sửa lịch sử. Không tái lập 27,52%.

### T6 — Benchmark GPU (số chính thức, cấu hình GPU)
- Lệnh: `python -m eval.latency_sweep --api <URL> --image data/nom/hoanh_phi/tnvnpf-ct-004.jpg --warmup 2 --runs 20 --tag gpu --out results/bench_gpu`. 5 cỡ, mỗi cỡ 2 warm-up + 20 lượt đo, tuần tự. Kết quả: 0 vấn đề.
- File: `results/bench_gpu/latency_gpu_20261214T105025.{md,json}`. Bảng trong `results/SUMMARY.md` mục 2.1.
- Chỉnh sửa script trong lúc làm: (a) lưu từng kích thước ra file partial để không mất dữ liệu nếu runtime ngắt; (b) thêm `mean` (trước đó thiếu) và tính lại thống kê từ từng lượt đo của lần chạy đã có (không gửi request mới).
- Ảnh cỡ 1024 và 1280 được phóng to từ nguồn 1000 px (ghi `upscaled: true`).

### Bằng chứng overlay phía server (không phải camera)
- `results/evidence/overlay_server_render/`: hai ảnh PIL vẽ polygon GPU thật lên ảnh gốc. Kiểm tra hợp đồng tọa độ, không phải kiểm trình duyệt.

### Kiểm tra và bảo mật
- Quét theo hostname tunnel cụ thể trên mọi file theo dõi và file mới (trừ `data/`): không có kết quả. Chỉ còn placeholder `xxxx.trycloudflare.com`.
- Không có `.mp4`, `node_modules`, `.venv`, model weights trong repo. `results/` ~1,2 MB.
- `npm audit`: 2 cảnh báo (cross-spawn critical, minimatch low) ở công cụ dev; đã áp dụng `npm audit fix` không phá vỡ. Kết quả: **0 vulnerabilities**; lint (exit 0), build, 20 test frontend vẫn xanh. Không dùng `--force`.
- `pip-audit`: chưa chạy.

### Tests
- `python -m pytest -q` → **85 passed** (server 57 + eval 28; gồm test mới cho `error_analysis`).
- `npm test` → 20 passed; `npm run lint` exit 0; `npm run build` OK.

### Gate
- MVP gate **chưa đạt** (M2 thiếu bằng chứng hình ảnh/video lưu trong repo, và chưa ghi nhận kiểm hai tỷ lệ viewport). Chi tiết: `docs/MVP_GATE.md`.
- Chưa bắt đầu P1 (T5, S1, Kim Hán Nôm, tinh chỉnh). Không fine-tune.

---

## Kiểm tra endpoint GPU mới (14/12/2026, UTC)

- Endpoint tạm (URL không ghi trong tài liệu) do Human Reviewer cung cấp, chạy trên Kaggle Tesla T4 (runtime không bị khởi động lại hay tắt).
- `GET /health`: HTTP 200, `{"ok": true, "backend": "paddle"}`.
- `GET /info`: `backend: paddle`, `mock: false`, `requested_device: gpu:0`, `actual_device: gpu:0`, `device_label: GPU`, Tesla T4, driver 580.178.04, CUDA 13.0, paddle 3.3.1, paddleocr 3.8.0, PP-OCRv5 server det/rec. `device_evidence`: bộ nhớ GPU tăng 3 → 395 MiB.
- `POST /ocr` (`tnvnpf-hp-001.jpg`): text `神巨测`, score 0,8748, `mock: false`, `inference_ms` 61,3.
- Không có CPU fallback. Không chạy experiment mới trong bước này.

---

## Phiên 14/12/2026 (UTC, tiếp) — Đóng P0 snapshot, bảo toàn baseline, triển khai và đo Live AR (P1, T5)

- Bảo toàn baseline: tag cục bộ `snapshot-baseline-v1` (không push). Chế độ Live AR là nhánh riêng trong `App.jsx` (`mode`); luồng snapshot không đổi.
- **Ảnh bằng chứng** (`docs/img/`, đọc trực tiếp): `camera_gpu_landscape.png` và `camera_gpu_portrait.png` (GPU, Tesla T4, hai bố cục viewport, polygon khớp chữ); `fake_camera.png`, `fake_upload.png` (MOCK, chỉ kiểm giao diện). Ghi trong `docs/img/README.md`.
- **Nhóm kiểm toán A/B/C**: **không tìm thấy định nghĩa** trong repo, plan, AGENTS, nhật ký hay tài liệu đã đọc. Không tự suy diễn; ghi là hạn chế mở của gate và cần người phụ trách cung cấp.
- **Đóng P0 snapshot**: M2 PASS (xác nhận 28/28 + ảnh GPU); M1, M4–M7 PASS theo `docs/MVP_GATE.md`. Gate đóng với điều kiện ghi rõ mục A/B/C.

### T5 — Live AR (P1), đã triển khai
- `web/src/lib/tracker.js`: Lucas–Kanade pyramid (3 mức), đặc trưng Shi–Tomasi theo lưới, ước lượng similarity RANSAC + tinh chỉnh bình phương tối thiểu, theo dõi chuỗi tích lũy, phát hiện mất theo dõi (điểm ít, inlier thấp, bước phóng đại bất thường). Không phụ thuộc thư viện ngoài.
- `web/src/lib/liveController.js`: một chuỗi theo dõi duy nhất; tối đa một yêu cầu OCR đang bay; bù trễ bằng `C_now ∘ C_send⁻¹`; mất theo dõi → khởi động lại chuỗi, loại kết quả cũ, tái bắt ngay; temporal fusion (ghép track theo IoU, bỏ phiếu văn bản); `onFailure` giải phóng slot khi lỗi mạng. Có công tắc `compensate` cho đối chứng ablation.
- `web/src/LiveAR.jsx`: preview liên tục (rAF), theo dõi ở 640 px và 12 fps, gửi khóa OCR qua `postFrame` (timeout, lỗi rõ), overlay vẽ trên chính khung đang hiển thị, HUD (trạng thái, khoảng cách khóa, thời gian theo dõi, độ trễ OCR, số liệu chuỗi). Giải phóng camera khi tắt, rời chế độ, hoặc unmount.
- `web/src/App.jsx`: thanh chế độ "Chụp ảnh (ổn định)" / "Live AR (thử nghiệm)"; chuyển sang Live tắt camera snapshot.
- `web/scripts/eval_tracking.mjs` + `web/src/lib/synthetic.js` + `eval/tracking_prepare.py`: đánh giá trên chuỗi biến đổi đã biết từ ảnh thật `tnvnpf-ct-004.jpg`; cấu hình `results/tracking/config.json`; cache xám không commit (`results/tracking/_cache/`, đã gitignore).

### Kiểm thử
- Frontend: `node --test` trên `tracker.test.js` (7), `liveController.test.js` (6), và các test cũ (20) → **33 pass**.
- Python: `pytest -q` → **85 pass** (không đổi).
- `npm run lint` exit 0; `npm run build` OK.
- Không chạy trình duyệt (không có phiên tự động hóa đáng tin cậy; không thử lại công cụ đã treo). Kiểm trên camera vật lý và trên GPU trong giao diện: **HUMAN_PENDING** (`docs/R3_LIVE_AR_CHECKLIST.md`).

### Kết quả đánh giá (SYNTHETIC, `results/tracking/eval_tracking_2026-12-14T1219.*`)
- center err TB: snapshot 38,5 px · live không bù 11,9 px · live đầy đủ 0,04 px (bộ phát hiện chính xác) / 0,95 px (nhiễu 3 px).
- Khung IoU≥0,5 trên 300: snapshot 80,0% · live 92,3%.
- Mất theo dõi (nhiễu 9 khung): 10 lần; hiển thị kết quả mới sau 7 khung (snapshot 28).
- Jitter cảnh tĩnh + nhiễu ±3 mức xám: 0,001 px (chỉ thuật toán, không phải camera).
- Hợp nhất văn bản với 30% OCR sai: 100% khung đúng (bỏ phiếu) so với 67,9% (kết quả mới nhất).
- Thời gian mỗi khung theo dõi (Node): TB 8,7 ms, p95 13,1 ms.

### Chưa làm / giới hạn
- Clip video thật ≥3 clip và accuracy trên dữ liệu thật: **NOT_RUN** (L13, L14 trong `docs/LIVE_AR_GATE.md`).
- Kiểm trên camera vật lý: **HUMAN_PENDING** (R3).
- Trình duyệt chưa chạy; LiveAR chưa được kiểm mount trong môi trường trình duyệt.
- Không push; commit cục bộ chỉ sau khi rà soát.

---

## Phiên hoàn thiện — đóng băng phạm vi, nghiệm thu và đóng dự án (14/12/2026)

Mục tiêu: đóng phát triển tính năng; đồng bộ trạng thái; rà soát mã; hiệu chỉnh diễn giải; lập báo cáo cuối. Không thêm tính năng hay kiến trúc mới.

### Xác nhận của người (không do agent thực hiện)
- **R3 — Live AR trên camera vật lý: 14/14 PASS** (ThinkPad L14 Gen 6 · Windows 11 26H2 · Edge 159.0.4402.55 · camera tích hợp 1920×1080 · localhost · GPU Tesla T4 Kaggle). Ghi nhận đầy đủ tại `docs/R3_LIVE_AR_CHECKLIST.md`. Mục gương (#12) cần xác nhận phạm vi vì Live AR dùng camera sau.
- R2 (snapshot, 28/28) được đối chiếu: môi trường không ghi trong R2, được ghi trong R3.

### Rà soát mã và sửa lỗi đã chứng minh
- Rà soát `tracker.js`, `liveController.js`, `LiveAR.jsx`, camera lifecycle, tích hợp API OCR, snapshot.
- **Lỗi đã chứng minh (đã sửa):** track giữ khung neo đã hết hạn trong lịch sử 300 khung; `overlay()` rơi về `IDENTITY` nên polygon hiển thị ở tọa độ cũ tuyệt đối. Test hồi quy `track không bao giờ hiển thị với biến đổi đồng nhất…` cho thấy lệch 79,2 px trước khi sửa. Sau sửa: track bị gỡ khi khung neo hết hạn; bộ ghép không nhận `null`.
- Không sửa: thuật toán theo dõi, kiến trúc, phụ thuộc.
- **Ghi nhận, không sửa (không đủ bằng chứng là lỗi nghiêm trọng):** `busyRef` trong `LiveAR.jsx` có thể bị xóa muộn khi phiên bị dừng và bật lại trong lúc yêu cầu cũ chưa xong; yêu cầu cũ đã bị hủy khi dừng. Không tái hiện được. Ghi trong `docs/LIMITATIONS.md` mục 10.

### Hiệu chỉnh diễn giải thực nghiệm
- Phân tích lỗi: thay thế 2 429 (54,9%) là nhóm lớn nhất; xóa 1 833 (41,4%); chèn 161 (3,6%). Đã bỏ cách diễn đạt "thiếu ký tự là lỗi chủ đạo" và quy xóa riêng cho khâu phát hiện. Sửa `eval/error_analysis.py` và báo cáo dẫn xuất (`*_errors.md`) từ JSON gốc không đổi. Không chạy lại GPU.
- `before_reversal_raw`: chỉ đo khi không áp dụng bước đảo chuỗi trong từng khung; không đo toàn bộ thuật toán sắp thứ tự. Sửa `eval/run_eval.py` (chú thích), `METRICS`, `SUMMARY`, `LIMITATIONS`.
- Chênh lệch raw − s2t gộp nhiều phép chuẩn hóa; không gọi là lỗi giản/phồn thuần túy.
- Phiên âm: coverage là tỷ lệ tra được, không phải độ chính xác (đã nhất quán trong tài liệu).
- Client overhead không chỉ là mạng: gồm tunnel, mã hóa, phân tích JSON.
- CER lịch sử 27,52% không so trực tiếp với 33,07%.
- Nhãn vẫn UNVERIFIED.
- Metric theo dõi: mẫu số được ghi rõ (center err trên khung có kết quả; IoU TB trên toàn bộ khung với khung mất = 0; khung IoU≥0,5 trên toàn bộ khung; khung mất được tính trong sai số baseline). Xác nhận bằng lần chạy lại `eval_tracking_2026-12-14T1237` (trùng `…T1219`).

### Tài liệu cập nhật
- `docs/MVP_GATE.md` (viết lại: P0 PASS, không còn điều kiện A/B/C), `docs/LIVE_AR_GATE.md` (viết lại: functional PASS, T5 NOT_RUN/DEFERRED, tách ba trạng thái), `docs/TASK_STATUS.md` (checkpoint duy nhất có hiệu lực), `docs/LIMITATIONS.md` (viết lại; có mục hạng mục hoãn), `docs/QA.md`, `docs/DEMO_RUNBOOK.md` (viết lại; có phương án dự phòng), `docs/slides_outline.md`, `docs/R2_CAMERA_CHECKLIST.md` (trạng thái), `docs/R3_LIVE_AR_CHECKLIST.md` (kết quả 14/14), `results/SUMMARY.md` (trạng thái, mẫu số), `README.md`, `docs/FINAL_REPORT.md` (mới).

### Kiểm thử và hygiene
- Python: `pytest -q` → 85 passed. Frontend: `npm test` → 34 passed. `npm run lint` exit 0. `npm run build` OK.
- Quét hostname tunnel (cả hai URL đã dùng) và mẫu secret/token/private key trên mọi file theo dõi và mới: không có kết quả.
- Không có `.mp4`, `node_modules`, `.venv`, `.env`, model weights trong repo. Cache `results/tracking/_cache/` và `server/data/` đã gitignore.

### Chưa làm (có chủ đích, theo phạm vi đóng băng)
- Clip video thật ≥3 (T5), accuracy video thật, jitter camera thật, các hạng mục hoãn liệt kê trong `docs/LIMITATIONS.md`.

---

## Bàn giao cuối (14/12/2026)

- Người phụ trách chấp nhận bản hoàn thiện đóng băng.
- **R3 mục 12 (gương camera): N/A — ngoài phạm vi đóng băng.** Live AR dùng camera sau, không có đường lật gương. Các mục áp dụng: **13/13 PASS** (mục 1–11, 13, 14). Cập nhật đồng bộ tại `docs/R3_LIVE_AR_CHECKLIST.md`, `docs/LIVE_AR_GATE.md`, `docs/FINAL_REPORT.md`, `docs/LIMITATIONS.md`, `docs/QA.md`, `docs/slides_outline.md`, `docs/TASK_STATUS.md`, `results/SUMMARY.md`.
- Chỉ cập nhật tài liệu; không thay đổi mã, dữ liệu, kết quả đo hay bằng chứng.
- Được ủy quyền push `demo` lên `origin/demo`: không force-push, không merge `main`, không push nhánh khác, không sửa dữ liệu được bảo vệ. Giữ tag `snapshot-baseline-v1`.
- Dừng phát triển tính năng sau bàn giao.
