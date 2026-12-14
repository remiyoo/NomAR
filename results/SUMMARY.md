# SUMMARY — nguồn duy nhất cho mọi con số dùng trong slide/báo cáo

Cập nhật: 14/12/2026 · commit code: `07a09d1f91de402859907a3d094c55f65578d039` (nhánh `demo`, đã push) + thay đổi T4–T9 chưa commit.
Mọi số bên dưới đều có file nguồn trong repo. **Số không có dòng trong file này thì không đưa vào slide/báo cáo.**

Trạng thái: `VERIFIED` (chạy thật, có bằng chứng) · `UNVERIFIED` (nhãn chưa được xác nhận) · `HUMAN_VERIFIED_PASS` (xác nhận của người, không phải agent) · `MOCK` · `CPU_FALLBACK` · `NOT_RUN` · `BLOCKED`.

## 1. Trạng thái tiêu chí
Xem chi tiết: [`docs/MVP_GATE.md`](../docs/MVP_GATE.md). **P0 snapshot gate đóng** (xem `docs/MVP_GATE.md`); nhóm sửa lỗi A/B/C chưa xác nhận được.

| Mã | Trạng thái |
|---|---|
| M1 server + GPU | VERIFIED (R1) |
| M2 web camera AR snapshot | PASS: HUMAN_VERIFIED_PASS 28/28 + ảnh GPU trong `docs/img/` (hai bố cục viewport) |
| M3 video/tracking | NOT_RUN (clip thật); theo dõi Live AR đo trên chuỗi tổng hợp (mục 7) |
| M4 eval + latency GPU | VERIFIED (số đo thật, nhãn UNVERIFIED) |
| M5 SUMMARY | file này |
| M6 tài liệu | VERIFIED (viết xong; số khớp file này) |
| M7 repo sạch | VERIFIED khi kiểm trước commit |

## 2. Số GPU đã xác minh (VERIFIED)

Phiên: Kaggle, **2 × Tesla T4**, GPU `gpu:0`, driver 580.178.04, CUDA runtime 13.0, cuDNN 9.13.0, PaddlePaddle **3.3.1** (`paddlepaddle-gpu`), PaddleOCR **3.8.0**, model `PP-OCRv5_server_det` + `PP-OCRv5_server_rec`, FP32 mặc định, `enable_mkldnn` không áp dụng. Nguồn: `results/evidence/r1_kaggle_tesla_t4_20261214/`, `docs/R1_VERIFICATION.md`.

### 2.1 Độ trễ API (T6) — `results/bench_gpu/latency_gpu_20261214T105025.md`
Ảnh nguồn `tnvnpf-ct-004.jpg` 1000×667. Cạnh dài 480/640/800 không phóng to; 1024/1280 **phóng to từ ảnh nguồn** (upscaled). Mỗi cỡ: 2 lượt warm-up (loại), **20 lượt đo**, tuần tự. Đơn vị ms.

`server_ms` (thời gian server báo):

| cạnh dài | ảnh gửi | n | mean | p50 | min | max | p95 |
|---|---|---|---|---|---|---|---|
| 480 | 480×320 | 20 | 75.2 | 75.1 | 74.6 | 75.7 | 75.7 |
| 640 | 640×427 | 20 | 102.7 | 98.8 | 96.6 | 110.1 | 110.0 |
| 800 | 800×534 | 20 | 116.0 | 106.8 | 103.3 | 153.2 | 152.5 |
| 1024 (upscaled) | 1024×683 | 20 | 159.8 | 143.0 | 138.5 | 216.1 | 208.7 |
| 1280 (upscaled) | 1280×854 | 20 | 221.8 | 218.4 | 214.4 | 280.0 | 228.0 |

`request_total_ms` (client đo từ lúc gửi đến lúc đọc xong, qua URL công khai):

| cạnh dài | n | mean | p50 | min | max | p95 |
|---|---|---|---|---|---|---|
| 480 | 20 | 782.6 | 736.0 | 627.4 | 1332.2 | 1172.4 |
| 640 | 20 | 890.3 | 858.5 | 740.5 | 1333.3 | 1148.1 |
| 800 | 20 | 956.7 | 880.5 | 769.0 | 1341.1 | 1340.9 |
| 1024 (upscaled) | 20 | 1385.1 | 1415.9 | 942.7 | 2076.8 | 1739.3 |
| 1280 (upscaled) | 20 | 1619.5 | 1625.5 | 1002.3 | 2862.2 | 1953.9 |

**Đọc đúng:**
- `client_overhead_ms` = `request_total_ms − server_ms` ≈ 600–1400 ms trên URL công khai. Đây là phần ngoài server (tunnel, mạng, mã hóa, phân tích JSON); **không** được gọi là độ trễ mạng riêng, và tách riêng chưa đo.
- Thời gian suy luận tăng theo cạnh dài; từ 1024 trở đi ảnh bị phóng to nên không đo được chi phí "đúng độ phân giải".
- Cold start (lấy từ `/info`): `init_ms` 3319, `first_inference_ms` 688 (một lần, không tính vào bảng).
- **Không có số CPU để so.** Không được suy ra tăng tốc GPU so với CPU.

### 2.2 Số đo tay của Human Reviewer (sơ bộ, KHÔNG phải benchmark)
Request tay: 811, 777, 1100, 900, 800 ms → mean 877,6 · median 811 · min 777 · max 1100. Nguồn: `docs/R2_CAMERA_CHECKLIST.md`. Không trộn vào bảng 2.1.

## 3. Đánh giá OCR (T4) — nhãn UNVERIFIED, chỉ tham khảo

Trạng thái chung: **UNVERIFIED** (mọi nhãn chưa có người kiểm chứng). Chỉ số: CER micro = tổng edit distance / tổng ký tự GT. **raw** là chỉ số chính; các cấu hình chuẩn hóa là phụ, báo riêng.

### 3.1 Bộ `data/test-set` — 90 ảnh (15 gốc + 75 biến thể tổng hợp)
Nguồn: `results/eval_gpu/eval_gpu_testset_20261214T104704.md` (+ `.json`, `.csv`), phân tích lỗi `..._errors.md`. Phiên GPU ở mục 2. Lỗi API: 0. Tổng ký tự GT: 13 374.

| Nhóm | Ảnh | raw CER | nfkc_ws | nfkc_ws_han | nfkc_ws_han_s2t | before_reversal_raw | coverage phiên âm TB |
|---|---|---|---|---|---|---|---|
| **Tất cả** | 90 | **33,07%** | 33,07% | 32,70% | 30,28% | 33,09% | 86,05% |
| original | 15 | 31,63% | 31,63% | 31,15% | 28,73% | 31,63% | 86,41% |
| blur | 15 | 34,23% | 34,23% | 33,93% | 31,28% | 34,23% | 86,16% |
| exposure | 15 | 32,12% | 32,12% | 31,82% | 29,49% | 32,12% | 85,83% |
| glare_noise | 15 | 31,14% | 31,14% | 30,88% | 28,41% | 31,14% | 86,29% |
| perspective | 15 | 34,05% | 34,05% | 33,80% | 31,42% | 34,05% | 85,78% |
| rotate | 15 | 35,26% | 35,26% | 34,65% | 32,36% | 35,35% | 85,81% |

Ghi chú:
- So với ảnh gốc (31,63%), các biến thể thay đổi từ −0,5 điểm (glare_noise, thấp hơn gốc) đến +3,6 điểm (rotate). Mức thay đổi nhỏ trên bộ này.
- Coverage phiên âm 86% là tỷ lệ chữ tra được, **không phải độ chính xác phiên âm**.
- Chênh raw − s2t ≈ 2,8 điểm: lỗi do khác dạng chữ giản/phồn (model trả chữ giản, GT giữ phồn), không phải lỗi nhận dạng hoàn toàn.

**Phân tích lỗi (`..._errors.md`)**, trên tổng 4 423 thao tác sửa:
- Xóa (model bỏ sót ký tự): **1 833** (41%). Thay thế: 2 429 (55%). Chèn (thừa): 161 (4%). Thiếu ký tự là lỗi chủ đạo.
- Cặp nhầm phổ biến nhất: 爲→為 (132), 時→寺 (42), 參→参 (38), 入→八 (23), 名→各 (21). Nhiều cặp là biến thể dạng chữ hoặc giản/phồn, không phải lỗi hình ảnh hoàn toàn.
- Số khung so với số annotation (trên 90 ảnh): **31** bằng nhau, **33** ít khung hơn, **26** nhiều khung hơn. Dấu hiệu lỗi phát hiện/tách dòng ở cả hai chiều.
- Tác động sắp thứ tự đọc: `before_reversal_raw` 33,09% so với raw 33,07% — **không đáng kể** trên bộ này.

### 3.2 Bộ hoành phi ảnh chụp `data/nom/label.csv` — 13 ảnh
Nguồn: `results/eval_gpu/eval_gpu_hoanh_phi_20261214T104726.md`. Nguồn nhãn `nom_foundation`, **UNVERIFIED** (chưa có người kiểm). 51 ký tự GT. Lỗi API: 0.

- raw CER **58,82%**; nfkc_ws_han_s2t **52,94%**.
- Ảnh tệ nhất: `tnvnpf-hp-007` (250%, 9 ký tự thừa) — mô hình đọc cả chữ khác trong ảnh không có trong nhãn. Đây là **giả thuyết về phạm vi nhãn** (nhãn chỉ phủ một phần chữ hiển thị), chưa kiểm chứng. `tnvnpf-hp-012` (167%, 4 thừa).
- Chữ không rõ/mờ và bố cục nhiều dòng làm giảm chất lượng.

### 3.3 Ảnh không có nhãn `data/test-set/real-images/` — 10 ảnh
Nguồn: `results/eval_gpu/unlabeled_predictions_20261214T104753.md`. **Không tính CER** (không có ground truth). Chỉ là dự đoán để phân tích, không phải đúng/sai đã xác nhận. Lỗi API: 0. Số khung dự đoán từ 3 đến 47.

### 3.4 Chạy thử
`results/eval_smoke/`: 3 bản ghi (một ảnh gốc và hai biến thể) để kiểm tra pipeline trước khi chạy đủ. Không dùng làm số báo cáo.

### 3.5 Không so sánh với số lịch sử
Số **27,52%** (175/636, 60 ảnh) là kết quả lịch sử, phương pháp khác (cắt dòng theo GT, 60 ảnh), **chưa tái lập**. Không được trình bày như so sánh trực tiếp với 33,07% (90 ảnh, toàn ảnh qua API).

## 4. Số lịch sử (chưa tái lập; không dùng làm kết quả chính)

| Số | Giá trị | Phạm vi | Trạng thái |
|---|---|---|---|
| 263,44 ms (p95 437,10 ms) | bước recognition, ảnh cột đã crop | CPU Kaggle | lịch sử, NOT_RUN tái lập; không phải độ trễ API |
| 9,4 s | API ảnh 442×694 | CPU Colab, oneDNN tắt | lịch sử |
| 18,6 s server / 19,6 s tổng | ảnh 800×800 | CPU Colab | lịch sử |
| CER 27,52% | 60 ảnh NomNaOCR | nhãn UNVERIFIED | lịch sử |

## 5. Quan sát CPU cục bộ (chỉ để kiểm API, KHÔNG phải benchmark)
Windows, Intel không NVIDIA, paddlepaddle 3.3.1 CPU, ảnh 442×694, 2 lượt: ≈ 6,7–7,4 s/lượt. Trạng thái `CPU_FALLBACK`. Không dùng để so với GPU.

## 6. Số nào nói ở đâu

| Nói | Được phép khi | Không được nói |
|---|---|---|
| "AR camera snapshot" | M2 có bằng chứng hình ảnh (còn thiếu) + xác nhận người | "AR thời gian thực", "tracking" |
| "OCR chạy trên GPU" | R1 + `/info` `GPU` (đã có) | dựa vào nvidia-smi hay `is_compiled_with_cuda` |
| CER 33,07% | nêu cùng nhãn UNVERIFIED, raw là chính | "benchmark đã xác nhận" |
| Độ trễ 75 ms–1,6 s | nêu cùng cạnh dài, n=20, warm-up, URL công khai | "độ trễ mạng" cho `client_overhead` |
| p95 | chỉ khi n ≥ 20 (đã đủ) | p95 từ n < 20 |
| Phiên âm 86% | "tỷ lệ tra được" | "độ chính xác phiên âm" |
| Tăng tốc GPU | cần đối chứng CPU cùng môi trường (chưa có) | bất kỳ con số tăng tốc nào |

## 7. Live AR — theo dõi cục bộ (P1, T5) — MEASURED_SYNTHETIC

Nguồn: `results/tracking/eval_tracking_2026-12-14T1219.{md,json}`; cấu hình `results/tracking/config.json`; chuỗi từ ảnh thật `tnvnpf-ct-004.jpg` (cache tái tạo bằng `python -m eval.tracking_prepare`). Lệnh: `cd web && node scripts/eval_tracking.mjs`.

**Phạm vi:** 300 khung, 15 khung/giây, 480×270, chuyển động mượt đã biết (tịnh tiến, xoay nhỏ, phóng nhẹ). Ground truth biến đổi chính xác; hình chữ nhật tham chiếu chú thích thủ công (không từ OCR). Bộ phát hiện giả lập có trễ 6 khung, khóa mỗi 30 khung. Đây là đánh giá thuật toán, **không** phải kết quả hiện trường hay trên camera.

| Biến thể | khung có kết quả | center err TB (px) | p95 (px) | IoU≥0,5 (trên 300 khung) |
|---|---|---|---|---|
| snapshot_static (baseline, không theo dõi) | 294/300 | 38,5 | 68,5 | 240/300 (80,0%) |
| live_no_comp (theo dõi, không bù trễ) | 277/300 | 11,9 | 19,7 | 277/300 (92,3%) |
| live_full (theo dõi + bù trễ) | 277/300 | **0,04** | 0,09 | 277/300 (92,3%) |

Với bộ phát hiện nhiễu ±3 px: live_full center err TB **0,95 px**, p95 1,93 px.

| Chỉ số | Giá trị | Ghi chú |
|---|---|---|
| Mất theo dõi (đoạn nhiễu 9 khung) | 10 lần | chuỗi khởi động lại; kết quả OCR cũ bị loại |
| Từ cuối đoạn mất đến kết quả mới hiển thị | live 7 khung · snapshot 28 khung | ≈ 467 ms so với ≈ 1,87 s ở 15 fps |
| Độ nhất quán tracker–detector (`tracking_detector_iou`) | 0,999 (chính xác) · 0,952 (nhiễu 3 px) | độ nhất quán, không phải accuracy |
| Thời gian mỗi khung theo dõi | TB 8,7 ms, p95 13,1 ms | Node, CPU; không phải trình duyệt |
| Jitter trên cảnh tĩnh + nhiễu cảm biến ±3 mức xám | 0,001 px | chỉ của thuật toán; **không** phải jitter camera thật |
| Hợp nhất văn bản, OCR trả sai 30% | 100% khung đúng (bỏ phiếu) · 67,9% (kết quả mới nhất) | dữ liệu giả lập, tất định |

Ý nghĩa: bù trễ là phần đóng góp lớn nhất (≈ 11,9 px → 0,04 px trong điều kiện lý tưởng). Các con số này chỉ đúng với chuyển động đã mô phỏng; chưa đo trên camera cầm tay thật (xem R3 và `docs/LIVE_AR_GATE.md`).
