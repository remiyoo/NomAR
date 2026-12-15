# REPO_MAP — kết quả Phase 0 (audit)

- Ngày audit: 14/12/2026
- HEAD: `c931fac7457323efc9a3a67a78d296d59b6e584f` (nhánh `demo`; `main` là nhánh chính)
- Git trước khi sửa: chỉ có `AGENTS.md`, `plan.md` chưa được theo dõi (untracked). Không có thay đổi chưa commit của người khác.
- Trạng thái bằng chứng: các mục dưới đây là **VERIFIED** nếu ghi lệnh/kết quả; mọi con số lịch sử trong `plan.md` mục 1.1 vẫn chưa được tái lập (`NOT_RUN`).

## 1. Cây thư mục thực tế (bỏ `data/`, `node_modules`, `.venv`)

```text
NomAR/
  AGENTS.md  plan.md            (untracked, mới thêm)
  LICENSE  README.md            (README chỉ có "# NomAR")
  .gitignore                    (__pycache__/, .venv/, .DS_Store, .vscode)
  requirements.txt              (gốc: "Pillow>=10.0" — không đụng)
  synth_images.py               (gốc — không đụng)
  scripts/video_demo.py         (121 dòng; CLI script, chưa tách hàm)
  server/
    nom_ar_demo.ipynb           (11 cell; server FastAPI nằm trong cell 3, CPU)
    paddle.ipynb                (18 cell; bản sao + cell đánh giá recognition trên Kaggle, có output)
    predictions.csv             (90 dòng; ten_anh,chu_nhan_dien — output của paddle.ipynb cell 15)
    requirements.txt            (fastapi uvicorn python-multipart requests pillow numpy paddleocr — KHÔNG ghim phiên bản)
  web/
    package.json  vite.config.js  eslint.config.js  index.html
    src/App.jsx  main.jsx  App.css  index.css
    src/assets/ (hero.png, "hoành phi test.jpg" 800×800, "hoành phi.jpeg" 442×694, svg)
  docs/                         (mới: REPO_MAP, TASK_STATUS, AGENT_LOG)
```

### So với bố cục đích (plan.md mục 8)

| Đích | Thực tế |
|---|---|
| `server/app.py`, `ocr_backend.py`, `ordering.py`, `phien_am_service.py`, `tests/` | **Chưa có** — logic nằm trong cell notebook |
| `server/vendor/phien_am.py`, `build_unihan.py` | **Không có trong repo** (đã tìm `*.py` toàn repo). Hàm `phien_am()` trong notebook là **stub `return ""`** (chú thích "Triết sẽ thay bằng hàm thật"). Chưa có từ điển Unihan |
| `server/colab_launcher.ipynb` | Chưa có |
| `eval/` | Chưa có |
| `results/` | Chưa có |
| `docs/API.md`, `METRICS.md`, ... | Chưa có (chỉ REPO_MAP/TASK_STATUS/AGENT_LOG) |
| `scripts/video_demo.py` | Có |
| `Makefile` | Chưa có |

`measure_latency.py` (plan nhắc "nếu tìm thấy") **không tìm thấy**; chỉ có hàm `do_latency` trong cell 7 của notebook.

## 2. Dữ liệu (`data/`, KHÔNG sửa)

Đếm bằng `git ls-files` + `du` tại chỗ (không sao chép):

| Thư mục | Số file | Dung lượng | Ghi chú |
|---|---|---|---|
| `data/NomNaOCR/` | 44 358 | ~592 MB | `Patches` 38 334, `Pages` 5 919, `Raw` 101, `Ignores` 4 — dataset nguồn lớn |
| `data/test-set/` | 116 | ~6,4 MB | `imgs/` 15, `gts/` 15, `synths/` 75, `real-images/` 10 (R1–R10), `Label.txt` (15 dòng) |
| `data/nom/` | 14 | ~760 KB | `hoanh_phi/` 13 ảnh (`tnvnpf-hp-001..012`, `tnvnpf-ct-004`), `label.csv` |

- `test-set/Label.txt`: mỗi dòng `imgs/<tên>.jpg<TAB>[{"transcription","points","difficult"}, ...]` — đúng format plan mô tả; polygon 4 điểm.
- `test-set/gts/<tên>.txt`: dòng `x1,y1,...,x4,y4,transcription`.
- `test-set/synths/` 75 ảnh = 15 ảnh gốc × 5 biến thể (`_blur`, `_exposure`, `_glare_noise`, `_perspective`, `_rotate`); dùng GT của ảnh gốc. Biến thể phải cùng split với ảnh gốc.
- `test-set` có 60 ảnh đánh giá lịch sử (15 gốc + 45 biến thể); thư mục hiện có 15 + 75 = 90 (khớp `predictions.csv` 90 dòng). **Chưa rõ** 60 ảnh lịch sử là tập con nào — cần đối chiếu ở T4; trạng thái nhãn: `UNVERIFIED` (chưa có nguồn/người kiểm).
- `data/nom/label.csv`: cột `path,nguyên văn,phiên âm,nguồn`, 13 dòng, nguồn `nom_foundation`, có phiên âm tham chiếu. Đường dẫn dùng `\` (Windows). File **không có newline cuối**. Chưa có người kiểm/URL/quyền sử dụng → `UNVERIFIED` cho tới khi R3/nguồn được xác nhận. Ứng viên cho "ảnh thực địa có nhãn" ở T4.
- `test-set/real-images/R1–R10.jpg`: 10 ảnh thật, **không có nhãn** trong repo.
- Ảnh kích thước: `hoành phi.jpeg` 442×694 và `hoành phi test.jpg` 800×800 — trùng kích thước với hai log độ trễ lịch sử (9,4 s; 18,6 s).

## 3. Hợp đồng API hiện tại (từ notebook cell 3 + `web/src/App.jsx`)

- `GET /health` → `{"ok": true}`.
- `POST /ocr?huong=phai_sang_trai|trai_sang_phai`, multipart field `file`.
  - Server: `ImageOps.exif_transpose` → RGB → BGR numpy → `ocr.predict(arr)[0]` dưới `threading.Lock`.
  - Response: `{"boxes":[{"points":[[x,y]×4],"text","score","cx","cy","doc","doc_text","phien_am"}], "text", "phien_am", "huong", "latency_ms"}`.
  - Tọa độ `points` theo ảnh gửi lên (đã EXIF-transpose), **response không trả `image_width/height`** (frontend tự biết vì chính nó resize).
  - `score` luôn là float (không có `null`); `cx, cy, doc` bị lộ ra response.
  - Không có `/info`; không giới hạn kích thước upload; không có mã lỗi tùy biến.
  - CORS `allow_origins=["*"]`.
- Frontend (`App.jsx`): nhập URL server tay, chọn file → thu nhỏ cạnh dài 1280 (cố định, không chọn được) → POST → vẽ canvas (scale `min(1, 800/width)`) theo tọa độ trong ảnh đã thu nhỏ. Hiển thị `latency_ms` và tổng bấm→ra. **Không có camera**, không có `server_ms/request_total_ms/client_overhead_ms`, không hiển thị `phien_am_coverage` (server chưa có), không dùng `VITE_DEFAULT_API_URL`.
- `scripts/video_demo.py`: dùng `boxes[].points`, `doc_text`, `phien_am`; phụ thuộc cùng schema `/ocr` — mọi thay đổi schema phải giữ tương thích hoặc cập nhật script.
- `phien_am_coverage`, `image_width/height`, `/info`: là **thay đổi tối thiểu cần thêm** (ghi sẽ vào `docs/API.md` ở T1; giữ nguyên các field cũ để không phá frontend/script).

## 4. Cấu hình PaddleOCR trong notebook (chưa xác minh với phiên bản hiện hành)

- `paddlepaddle==3.0.0` (CPU index) + `paddleocr` **không ghim** (log notebook: Python 3.13 trên Colab).
- Khởi tạo: `PaddleOCR(text_detection_model_name='PP-OCRv5_server_det', text_recognition_model_name='PP-OCRv5_server_rec', use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, device='cpu', enable_mkldnn=False)`. `device='cpu'` chỉ ở `paddle.ipynb` cell 1; `nom_ar_demo.ipynb` không truyền `device`.
- Kết quả đọc: `res["rec_polys"]`, `res["rec_texts"]`, `res["rec_scores"]`.
- Tại thời điểm audit, `pip install --dry-run paddleocr` trên Python 3.13 Windows sẽ kéo `paddleocr 3.8.0` / `paddlex 3.8.0` — **khác** phiên bản lúc notebook chạy; API phải xác minh lại (T1/T2) trước khi tin tham số `device`, `enable_mkldnn`, `rec_polys`.

## 5. Trạng thái build / dependencies (lệnh thực tế)

| Hạng mục | Lệnh | Kết quả | Trạng thái |
|---|---|---|---|
| Web install | `cd web && npm install` | OK (6,5 s); `npm audit`: 2 vulnerabilities (1 low, 1 critical) — chưa xử lý, không nâng cấp hàng loạt trong MVP | VERIFIED |
| Web build | `cd web && npm run build` | `vite v8.3.8` ✓ 16 modules, `dist/assets/index-*.js` 223 kB | VERIFIED (chỉ chứng minh build, không chứng minh runtime) |
| Python venv | `C:\Users\ledoa\miniconda3\python.exe -m venv .venv` (Python 3.13.11) | OK. Python mặc định trên PATH là MSYS2 3.12.12, **không có pip** | VERIFIED |
| Server deps nhẹ | `pip install fastapi uvicorn python-multipart requests pillow numpy pytest httpx opencc-python-reimplemented` | OK: fastapi 0.168.0, uvicorn 0.56.0, pillow 13.0.0, numpy 2.5.5, pytest 9.2.0, httpx 0.29.0 | VERIFIED |
| PaddleOCR local | `pip install --dry-run paddleocr` | Resolve được (paddleocr 3.8.0, paddlex 3.8.0). **Chưa cài, chưa chạy** — không có `paddlepaddle` và không có GPU NVIDIA | NOT_RUN |
| GPU NVIDIA local | `nvidia-smi` | `command not found`; `Win32_VideoController` chỉ có `Intel(R) Arc(TM) 140T GPU (16GB)` | **BLOCKED** cho mọi bằng chứng GPU local (cần R1) |
| Camera thật | — | Chưa kiểm | NOT_RUN |
| Test | — | Chưa có test nào | NOT_RUN |

## 6. Nhánh Git

- Nhánh: `demo` (đang đứng), `main`; remote: `origin/main`, `origin/demo`, `origin/trung/web-demo`.
- `trung/web-demo`: đã merge (PR #2, commit `827d4559`) vào `demo`; `git branch --merged main` chỉ trả `main`, nên `demo` có thêm commit chưa vào `main` (`paddle test on jupyter notebook`, `add 13 hoanh_phi images`).
- Repo ~44,5k file tracked. Quét `find . -type f -size +5M` (bỏ `.git`, `node_modules`, `.venv`) trên cả `data/` và phần còn lại: **không có file >5 MB** (VERIFIED 14/12/2026).

## 7. File sở hữu / nhạy cảm — KHÔNG tự ý đổi

`data/**`, `synth_images.py`, `requirements.txt` (root), `test-set/**` (chỉ dùng đánh giá, không tune), `server/predictions.csv` (output lịch sử trên Kaggle, giữ nguyên), `server/*.ipynb` (notebook hiện có; giữ nguyên, logic được **sao chép** sang module mới thay vì sửa tại chỗ), `scripts/video_demo.py` (sửa ở T5/P1).

Không phát hiện secret / URL tunnel trong file đã theo dõi (chỉ chuỗi mẫu `https://xxxx.trycloudflare.com` trong placeholder/docstring).

## 8. Blockers

| # | Blocker | Ảnh hưởng | Cách xử lý |
|---|---|---|---|
| B1 | Không có GPU NVIDIA local (chỉ Intel Arc) | M1 GPU smoke, T2, T6, MVP gate | **R1**: reviewer cấp phiên Colab/Kaggle GPU và chạy launcher (agent chuẩn bị sẵn) |
| B2 | Không có camera/browser thật để agent tự kiểm | M2 camera | **R2**: checklist ngắn; agent chỉ có thể kiểm tự động bằng FakeBackend + browser tự động |
| B3 | `phien_am.py`/`build_unihan.py`/từ điển Unihan không có trong repo | T1 phiên âm | Triển khai adapter Unihan `kVietnamese` có nguồn + test + ghi giới hạn (đã được plan cho phép) |
| B4 | Phiên bản PaddleOCR hiện hành (3.8.0) khác phiên bản của notebook | T1/T2 | Xác minh API thực tế trên runtime GPU; không suy đoán tham số |
| B5 | Nhãn `test-set` và `data/nom/label.csv` chưa có người kiểm | T4 | Giữ `UNVERIFIED`; R3 nếu có chuyên môn |

## 9. Bước tiếp theo

T1 (server module + FakeBackend + test) → T2 (launcher Colab/Kaggle GPU, chuẩn bị checklist R1) → T3 (web camera AR) → T4 → T6 → T7 → T8 → T9.
