# SUMMARY — nguồn duy nhất cho mọi con số dùng trong slide/báo cáo

Cập nhật cuối: 24/12/2026 (bổ sung EraX và benchmark mở rộng). Các tiêu chí M1–M7 dưới đây phản ánh mốc chốt Snapshot/Live AR ban đầu; kiểm thử và vệ sinh Git cuối cho phần mở rộng vẫn cần chạy lại. Commit chức năng dịch: `3849391d` (demo, đã push theo git log người dùng). Commit nền: `07a09d1f` (đã push `origin/demo`); bằng chứng và kết quả T4–T9 ở `2d87858b`; Live AR ở `17f94525`; hiệu chỉnh cuối ở commit hoàn thiện (xem `docs/TASK_STATUS.md`). Nhánh `main` không thay đổi.
Mọi số bên dưới đều có file nguồn trong repo. **Số không có dòng trong file này thì không đưa vào slide/báo cáo.**

Trạng thái: `VERIFIED` (chạy thật, có bằng chứng) · `UNVERIFIED` (nhãn chưa được xác nhận) · `HUMAN_VERIFIED_PASS` (xác nhận của người, không phải agent) · `MOCK` · `CPU_FALLBACK` · `NOT_RUN` · `BLOCKED`.

## 1. Trạng thái tiêu chí

Xem chi tiết: [`docs/MVP_GATE.md`](../docs/MVP_GATE.md). **P0 snapshot gate đóng** (xem `docs/MVP_GATE.md`). Các phát hiện kiểm toán cụ thể đã được xử lý; không còn điều kiện A/B/C.

| Mã                         | Trạng thái                                                                                                                     |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| M1 server + GPU            | PASS — R1 (ARTIFACT) + kiểm thử tự động                                                                                        |
| M2 web camera snapshot     | PASS — R2 HUMAN_VERIFIED_PASS 28/28 + ảnh GPU (ARTIFACT)                                                                       |
| M3 video/tracking (P1, T5) | DEFERRED — clip video thật ≥3 NOT_RUN; theo dõi Live AR đo trên chuỗi tổng hợp (SYNTHETIC, mục 7)                              |
| M4 eval + latency GPU      | PASS — số đo thật (ARTIFACT); nhãn UNVERIFIED                                                                                  |
| M5 SUMMARY                 | PASS — file này                                                                                                                |
| M6 tài liệu                | PASS — viết xong, đối chiếu với số liệu                                                                                        |
| M7 repo sạch               | PASS — quét hostname tunnel và secret trước commit                                                                             |
| **Live AR chức năng (P1)** | **PASS** — R3 HUMAN_VERIFIED_PASS 13/13 áp dụng (gương N/A) + kiểm thử tự động; xem `docs/LIVE_AR_GATE.md`                     |
| **Nghiên cứu T5 đầy đủ**   | **NOT_RUN / DEFERRED** — không hoàn thành theo kế hoạch gốc (clip thật, accuracy trên video thật); thu hẹp phạm vi có chủ đích |

## 2. Số GPU đã xác minh (VERIFIED)

Phiên: Kaggle, **2 × Tesla T4**, GPU `gpu:0`, driver 580.178.04, CUDA runtime 13.0, cuDNN 9.13.0, PaddlePaddle **3.3.1** (`paddlepaddle-gpu`), PaddleOCR **3.8.0**, model `PP-OCRv5_server_det` + `PP-OCRv5_server_rec`, FP32 mặc định, `enable_mkldnn` không áp dụng. Nguồn: `results/evidence/r1_kaggle_tesla_t4_20261214/`, `docs/R1_VERIFICATION.md`.

### 2.1 Độ trễ API (T6) — `results/bench_gpu/latency_gpu_20261214T105025.md`

Ảnh nguồn `tnvnpf-ct-004.jpg` 1000×667. Cạnh dài 480/640/800 không phóng to; 1024/1280 **phóng to từ ảnh nguồn** (upscaled). Mỗi cỡ: 2 lượt warm-up (loại), **20 lượt đo**, tuần tự. Đơn vị ms.

`server_ms` (thời gian server báo):

| cạnh dài        | ảnh gửi  | n   | mean  | p50   | min   | max   | p95   |
| --------------- | -------- | --- | ----- | ----- | ----- | ----- | ----- |
| 480             | 480×320  | 20  | 75.2  | 75.1  | 74.6  | 75.7  | 75.7  |
| 640             | 640×427  | 20  | 102.7 | 98.8  | 96.6  | 110.1 | 110.0 |
| 800             | 800×534  | 20  | 116.0 | 106.8 | 103.3 | 153.2 | 152.5 |
| 1024 (upscaled) | 1024×683 | 20  | 159.8 | 143.0 | 138.5 | 216.1 | 208.7 |
| 1280 (upscaled) | 1280×854 | 20  | 221.8 | 218.4 | 214.4 | 280.0 | 228.0 |

`request_total_ms` (client đo từ lúc gửi đến lúc đọc xong, qua URL công khai):

| cạnh dài        | n   | mean   | p50    | min    | max    | p95    |
| --------------- | --- | ------ | ------ | ------ | ------ | ------ |
| 480             | 20  | 782.6  | 736.0  | 627.4  | 1332.2 | 1172.4 |
| 640             | 20  | 890.3  | 858.5  | 740.5  | 1333.3 | 1148.1 |
| 800             | 20  | 956.7  | 880.5  | 769.0  | 1341.1 | 1340.9 |
| 1024 (upscaled) | 20  | 1385.1 | 1415.9 | 942.7  | 2076.8 | 1739.3 |
| 1280 (upscaled) | 20  | 1619.5 | 1625.5 | 1002.3 | 2862.2 | 1953.9 |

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

| Nhóm        | Ảnh | raw CER    | nfkc_ws | nfkc_ws_han | nfkc_ws_han_s2t | before_reversal_raw | coverage phiên âm TB |
| ----------- | --- | ---------- | ------- | ----------- | --------------- | ------------------- | -------------------- |
| **Tất cả**  | 90  | **33,07%** | 33,07%  | 32,70%      | 30,28%          | 33,09%              | 86,05%               |
| original    | 15  | 31,63%     | 31,63%  | 31,15%      | 28,73%          | 31,63%              | 86,41%               |
| blur        | 15  | 34,23%     | 34,23%  | 33,93%      | 31,28%          | 34,23%              | 86,16%               |
| exposure    | 15  | 32,12%     | 32,12%  | 31,82%      | 29,49%          | 32,12%              | 85,83%               |
| glare_noise | 15  | 31,14%     | 31,14%  | 30,88%      | 28,41%          | 31,14%              | 86,29%               |
| perspective | 15  | 34,05%     | 34,05%  | 33,80%      | 31,42%          | 34,05%              | 85,78%               |
| rotate      | 15  | 35,26%     | 35,26%  | 34,65%      | 32,36%          | 35,35%              | 85,81%               |

Ghi chú:

- So với ảnh gốc (31,63%), các biến thể thay đổi từ −0,5 điểm (glare_noise, thấp hơn gốc) đến +3,6 điểm (rotate). Mức thay đổi nhỏ trên bộ này.
- Coverage phiên âm 86% là tỷ lệ chữ tra được, **không phải độ chính xác phiên âm**.
- Chênh raw − s2t ≈ 2,8 điểm: gộp nhiều phép chuẩn hóa (NFKC, bỏ khoảng trắng, chỉ giữ chữ Hán, giản→phồn). Không tách riêng được phần giản/phồn; model có trả chữ giản trong khi nhãn giữ phồn, nhưng không diễn giải chênh lệch này là lỗi giản/phồn thuần túy.

**Phân tích lỗi (`..._errors.md`)**, trên tổng 4 423 thao tác sửa:

- Thay thế: **2 429** (54,9%) — nhóm lớn nhất. Xóa (ký tự GT không có trong dự đoán): 1 833 (41,4%), có thể do bỏ sót khi phát hiện hoặc nhận dạng (không tách được). Chèn (ký tự thừa): 161 (3,6%).
- Cặp nhầm phổ biến nhất: 爲→為 (132), 時→寺 (42), 參→参 (38), 入→八 (23), 名→各 (21). Nhiều cặp là biến thể dạng chữ hoặc giản/phồn, không phải lỗi hình ảnh hoàn toàn.
- Số khung so với số annotation (trên 90 ảnh): **31** bằng nhau, **33** ít khung hơn, **26** nhiều khung hơn. Dấu hiệu lỗi phát hiện/tách dòng ở cả hai chiều.
- `before_reversal_raw` (33,09%) chỉ đo khi **không áp dụng bước đảo chuỗi trong từng khung ngang chữ Hán**; không đo toàn bộ thuật toán sắp thứ tự. Chênh lệch 0,02 điểm trên bộ này.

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

### 3.6 Detection — khung dòng, bộ `data/test-set` (chỉ 15 ảnh gốc)

Nguồn: `results/detection/detection_20261216T052213.md, results/detection/detection_20261216T052213.json}`, script `eval/detection_eval.py`. Phiên GPU: `/info` ghi backend paddle, thiết bị GPU, Tesla T4, `mock=false`. Nhãn khung: `data/test-set/Label.txt` (**UNVERIFIED**).

**Phạm vi:** chỉ **15 ảnh gốc, 182 khung nhãn**. Không dùng 75 biến thể vì nhãn khung chỉ vẽ cho ảnh gốc (xoay và phối cảnh làm đổi hình học). Ảnh gửi nguyên kích thước. Ngưỡng ghép IoU ≥ 0,5; ghép 1-1 tham lam; IoU tính trên hình chữ nhật bao của mỗi khung; gộp micro trên toàn bộ ảnh.

| Chỉ số                          | Giá trị         |
| ------------------------------- | --------------- |
| Khung dự đoán / khung nhãn / TP | 168 / 182 / 141 |
| Precision                       | 83,93%          |
| Recall                          | 77,47%          |
| F1                              | 80,57%          |
| IoU TB của các cặp ghép được    | 0,802           |

Ghi chú: mẫu nhỏ, nhãn chưa kiểm chứng. Khung nhãn là khung từng dòng; model tách hoặc gộp dòng khác cách gán nhãn thì khung bị tính sai dù chữ đọc đúng (xem mục 3.1: số khung ≠ số annotation ở 59/90 ảnh). Không phải độ chính xác tổng quát.

## 4. Số lịch sử (chưa tái lập; không dùng làm kết quả chính)

| Số                          | Giá trị                           | Phạm vi               | Trạng thái                                      |
| --------------------------- | --------------------------------- | --------------------- | ----------------------------------------------- |
| 263,44 ms (p95 437,10 ms)   | bước recognition, ảnh cột đã crop | CPU Kaggle            | lịch sử, NOT_RUN tái lập; không phải độ trễ API |
| 9,4 s                       | API ảnh 442×694                   | CPU Colab, oneDNN tắt | lịch sử                                         |
| 18,6 s server / 19,6 s tổng | ảnh 800×800                       | CPU Colab             | lịch sử                                         |
| CER 27,52%                  | 60 ảnh NomNaOCR                   | nhãn UNVERIFIED       | lịch sử                                         |

## 5. Quan sát CPU cục bộ (chỉ để kiểm API, KHÔNG phải benchmark)

Windows, Intel không NVIDIA, paddlepaddle 3.3.1 CPU, ảnh 442×694, 2 lượt: ≈ 6,7–7,4 s/lượt. Trạng thái `CPU_FALLBACK`. Không dùng để so với GPU.

## 6. Số nào nói ở đâu

| Nói                  | Được phép khi                                                                 | Không được nói                                 |
| -------------------- | ----------------------------------------------------------------------------- | ---------------------------------------------- |
| "AR camera snapshot" | M2 có bằng chứng hình ảnh (`docs/img/camera_gpu_*.png`) + xác nhận người (R2) | "AR thời gian thực", "tracking"                |
| "OCR chạy trên GPU"  | R1 + `/info` `GPU` (đã có)                                                    | dựa vào nvidia-smi hay `is_compiled_with_cuda` |
| CER 33,07%           | nêu cùng nhãn UNVERIFIED, raw là chính                                        | "benchmark đã xác nhận"                        |
| Độ trễ 75 ms–1,6 s   | nêu cùng cạnh dài, n=20, warm-up, URL công khai                               | "độ trễ mạng" cho `client_overhead`            |
| Detection P/R/F1     | nêu cùng "15 ảnh gốc, 182 khung, nhãn UNVERIFIED"                             | "độ chính xác phát hiện chữ nói chung"         |
| p95                  | chỉ khi n ≥ 20 (đã đủ)                                                        | p95 từ n < 20                                  |
| Phiên âm 86%         | "tỷ lệ tra được"                                                              | "độ chính xác phiên âm"                        |
| Tăng tốc GPU         | cần đối chứng CPU cùng môi trường (chưa có)                                   | bất kỳ con số tăng tốc nào                     |

## 7. Live AR — theo dõi cục bộ (P1, T5) — MEASURED_SYNTHETIC

Nguồn: `results/tracking/eval_tracking_2026-12-14T1219.{md,json}`; cấu hình `results/tracking/config.json`; chuỗi từ ảnh thật `tnvnpf-ct-004.jpg` (cache tái tạo bằng `python -m eval.tracking_prepare`). Lệnh: `cd web && node scripts/eval_tracking.mjs`.

**Phạm vi:** 300 khung, 15 khung/giây, 480×270, chuyển động mượt đã biết (tịnh tiến, xoay nhỏ, phóng nhẹ). Ground truth biến đổi chính xác; hình chữ nhật tham chiếu chú thích thủ công (không từ OCR). Bộ phát hiện giả lập có trễ 6 khung, khóa mỗi 30 khung. Đây là đánh giá thuật toán, **không** phải kết quả hiện trường hay trên camera.

| Biến thể                                   | khung có kết quả | center err TB (px) | p95 (px) | IoU≥0,5 (trên 300 khung) |
| ------------------------------------------ | ---------------- | ------------------ | -------- | ------------------------ |
| snapshot_static (baseline, không theo dõi) | 294/300          | 38,5               | 68,5     | 240/300 (80,0%)          |
| live_no_comp (theo dõi, không bù trễ)      | 277/300          | 11,9               | 19,7     | 277/300 (92,3%)          |
| live_full (theo dõi + bù trễ)              | 277/300          | **0,04**           | 0,09     | 277/300 (92,3%)          |

Với bộ phát hiện nhiễu ±3 px: live_full center err TB **0,95 px**, p95 1,93 px.

| Chỉ số                                                  | Giá trị                                               | Ghi chú                                               |
| ------------------------------------------------------- | ----------------------------------------------------- | ----------------------------------------------------- |
| Mất theo dõi (đoạn nhiễu 9 khung)                       | 10 lần                                                | chuỗi khởi động lại; kết quả OCR cũ bị loại           |
| Từ cuối đoạn mất đến kết quả mới hiển thị               | live 7 khung · snapshot 28 khung                      | ≈ 467 ms so với ≈ 1,87 s ở 15 fps                     |
| Độ nhất quán tracker–detector (`tracking_detector_iou`) | 0,999 (chính xác) · 0,952 (nhiễu 3 px)                | độ nhất quán, không phải accuracy                     |
| Thời gian mỗi khung theo dõi                            | TB 8,7 ms, p95 13,1 ms                                | Node, CPU; không phải trình duyệt                     |
| Jitter trên cảnh tĩnh + nhiễu cảm biến ±3 mức xám       | 0,001 px                                              | chỉ của thuật toán; **không** phải jitter camera thật |
| Hợp nhất văn bản, OCR trả sai 30%                       | 100% khung đúng (bỏ phiếu) · 67,9% (kết quả mới nhất) | dữ liệu giả lập, tất định                             |

**Mẫu số và xử lý khung mất** (theo `web/scripts/eval_tracking.mjs`):

- _center err_ và _p95_: chỉ tính trên khung **có kết quả hiển thị** (mẫu số = cột "khung có kết quả").
- _IoU TB_: trung bình trên **toàn bộ 300 khung**; khung không có kết quả tính IoU = 0 (nên IoU TB phụ thuộc độ phủ).
- _khung IoU≥0,5_: đếm trên **toàn bộ 300 khung**. Với theo dõi đầy đủ, mọi khung có kết quả đều có IoU ≥ 0,5 (277/277); tỷ lệ 92,3% là độ phủ, không phải độ chính xác trên khung hiển thị.
- Khung mất theo dõi (đoạn nhiễu 150–158 và 6 khung chờ kết quả đầu) không có kết quả trong biến thể theo dõi. Biến thể baseline **không biết** mất theo dõi nên vẫn hiển thị polygon cũ; các khung này được tính trong sai số của baseline.
- Lần chạy lại sau khi sửa lỗi overlay (`eval_tracking_2026-12-14T1237`) cho kết quả trùng khớp lần chạy gốc (`…T1219`).

Ý nghĩa: bù trễ là phần đóng góp lớn nhất (≈ 11,9 px → 0,04 px trong điều kiện lý tưởng). Các con số này chỉ đúng với chuyển động đã mô phỏng; chưa đo trên camera cầm tay thật (xem R3 và `docs/LIVE_AR_GATE.md`).

## 8. Mở rộng benchmark trên NomNaOCR Validation

### 8.1. Dữ liệu và môi trường

- Nguồn: data/NomNaOCR/Pages/PaddleOCR-Validate.txt.
- 594 trang thuộc 9 nhóm dữ liệu.
- 7.903 annotation, trong đó 135 vùng bị bỏ qua (###).
- 7.768 vùng chữ hợp lệ.
- 90.482 ký tự ground truth.
- Không phát hiện ảnh lỗi hoặc trùng nội dung byte với tập train và test cũ.
- Trạng thái nhãn: UNVERIFIED.
- GPU: NVIDIA Tesla T4.
- PaddlePaddle 3.3.1, PaddleOCR 3.8.0.
- Detection: PP-OCRv5_server_det.
- Recognition: PP-OCRv5_server_rec.

Cả ba thực nghiệm đều hoàn thành trên GPU, không có lỗi thực thi
và sử dụng cùng một manifest.

### 8.2. Kết quả Detection

Nguồn: results/detection_full/summary.json.

| Chỉ số | Kết quả |
|---|---:|
| Số ảnh | 594 |
| Ground truth boxes hợp lệ | 7768 |
| Predicted boxes được tính | 7271 |
| True Positive | 5380 |
| False Positive | 1891 |
| False Negative | 2388 |
| Precision | 73,99% |
| Recall | 69,26% |
| F1-score | 71,55% |
| Mean IoU (cặp ghép) | 0,7755 |

Detection sử dụng đầu ra dt_polys, ngưỡng IoU >= 0,5
và ghép cặp một-một trên hình chữ nhật bao.

### 8.3. Kết quả Recognition

Nguồn: results/recognition_full/summary.json.

| Chỉ số | Kết quả |
|---|---:|
| Số vùng chữ | 7768 |
| Số ký tự GT | 90482 |
| Edit Distance | 26756 |
| CER raw | 29,57% |
| Exact Match | 7,34% |

Recognition được thực hiện trên các vùng chữ cắt theo ground truth.

### 8.4. Kết quả End-to-end OCR

Nguồn: results/e2e_full/summary.json.

| Chỉ số | Kết quả |
|---|---:|
| Số ảnh | 594 |
| Số ký tự GT | 90482 |
| Edit Distance | 35305 |
| CER raw | 39,02% |
| CER NFKC + bỏ khoảng trắng | 39,02% |
| CER nfkc_ws_han | 38,36% |
| CER nfkc_ws_han_s2t | 36,09% |
| CER giữ toàn bộ prediction | 39,30% |
| CER trên 566 ảnh không có vùng bỏ qua | 38,73% |

CER raw chính sử dụng quy tắc loại trừ prediction chỉ khớp
vùng annotation ###.

### 8.5. Kết quả theo nhóm

| Nhóm | Detection F1 | Recognition CER | End-to-end CER |
|---|---:|---:|---:|
| DVSKTT-1 | 61,83% | 23,07% | 40,09% |
| DVSKTT-2 | 68,12% | 29,42% | 41,09% |
| DVSKTT-3 | 86,36% | 22,76% | 26,94% |
| DVSKTT-4 | 84,65% | 25,11% | 29,50% |
| DVSKTT-5 | 81,91% | 23,47% | 28,50% |
| Lục Vân Tiên | 51,75% | 50,78% | 82,95% |
| Truyện Kiều 1866 | 52,11% | 51,13% | 80,65% |
| Truyện Kiều 1871 | 68,38% | 56,44% | 79,95% |
| Truyện Kiều 1872 | 1,05% | 60,87% | 95,00% |
| Tổng (micro) | 71,55% | 29,57% | 39,02% |

### 8.6. Nhận xét

- Tập dữ liệu mở rộng có quy mô và độ đa dạng lớn hơn
  tập đánh giá trước đây.
- Recognition đạt kết quả tốt hơn trên các nhóm
  Đại Việt sử ký toàn thư so với các tác phẩm chữ Nôm.
- Truyện Kiều 1872 có kết quả Detection rất thấp.
- CER End-to-end cao hơn CER Recognition độc lập
  9,45 điểm phần trăm.
- Không so sánh trực tiếp với baseline cũ để kết luận
  mô hình cải thiện hoặc suy giảm do khác dữ liệu
  và phương pháp đánh giá.

## 9. EraX — cấu hình và xác minh Dual GPU

- Kaggle, 2 × Tesla T4: PaddleOCR dùng GPU vật lý 0, EraX dùng GPU vật lý 1. Hai process độc lập, lần lượt cổng 8000 và 8001. Do CUDA_VISIBLE_DEVICES, EraX báo cuda:0 trong process riêng.
- PP-OCRv5_server_det + PP-OCRv5_server_rec; Paddle 3.3.1, PaddleOCR 3.8.0.
- erax-ai/EraX-Translator-V1.0, revision f28cb898746c9396a11497f8008312309ae7dc85; BF16, attention eager, PyTorch 2.11.0+cu130, Transformers 4.57.3; max_input_tokens 1024, max_new_tokens 128.
- Smoke Dual GPU: PASS (git 41d57fb3, bằng chứng nomar_dual_evidence.zip: dual_status.json, gpu_processes.json, nvidia_smi_dual.txt, translation_info.json). Tại ảnh chụp nvidia-smi: GPU 0 dùng 413 MiB, GPU 1 dùng 8377 MiB; đây là quan sát tại một thời điểm, không phải VRAM đỉnh. OCR qua proxy và dịch qua tunnel được người dùng xác nhận HTTP 200 sau commit 5ec4ac37.
- Snapshot (dịch theo nút) và Live AR (dịch bất đồng bộ, ổn định qua 2 kết quả OCR hợp lệ, cache tối đa 100 mục trong phiên Live AR): người dùng xác nhận đã kiểm tra. Chưa có đo định lượng hiệu năng Live AR sau tích hợp EraX. Launcher Dual GPU cập nhật là bản đề xuất cần chạy lại xác nhận.

## 10. Độ trễ EraX (translation-only)

Nguồn: results/translation_latency/summary.json và predictions.jsonl. 4 câu ngắn, 20 lượt đo/câu, 3 warm-up/câu loại khỏi thống kê; 80/80 HTTP thành công, không truncation. Đo qua proxy loopback trên Kaggle, không qua Cloudflare. p50/p95 dùng numpy.percentile (nội suy mặc định), đơn vị ms.

| Ký tự đầu vào | Inference p50 | Inference p95 | Request p50 | Request p95 | Token/s TB |
|---:|---:|---:|---:|---:|---:|
| 4 | 703,94 | 741,38 | 709,74 | 747,29 | 8,44 |
| 6 | 834,36 | 848,51 | 840,12 | 854,56 | 9,57 |
| 12 | 1166,99 | 1192,63 | 1172,58 | 1198,61 | 11,10 |
| 14 | 1652,57 | 1699,55 | 1658,28 | 1705,34 | 12,06 |

Không phải độ trễ Live AR hoặc độ trễ OCR + dịch; không suy rộng ra văn bản dài.

## 11. Chất lượng EraX trên nguyên văn (translation-only)

Nguồn: results/translation_nom_full/summary.json, results/translation_han_full/summary.json và predictions.jsonl tương ứng. SacreBLEU 2.6.0. CER/WER micro sau NFC + strip, giữ dấu câu, hoa/thường; BLEU/chrF cấp corpus (0–100). Không gộp nhiệm vụ phiên đọc Nôm và dịch nghĩa Hán.

| Nhóm | Mẫu | CER | WER | Exact Match | BLEU | chrF |
|---|---:|---:|---:|---:|---:|---:|
| Nôm → Quốc ngữ | 50 | 3,83% | 6,57% | 64% | 91,29 | 95,58 |
| Lục Vân Tiên | 20 | 2,48% | 6,90% | 70% | 85,12 | 94,66 |
| Truyện Kiều 1866 | 10 | 2,78% | 3,08% | 80% | 97,02 | 98,32 |
| Truyện Kiều 1871 | 10 | 2,33% | 2,90% | 80% | 98,41 | 99,15 |
| Truyện Kiều 1872 | 10 | 8,79% | 12,68% | 20% | 85,23 | 91,77 |
| Nôm có PUA | 19 | 5,21% | 8,33% | 52,63% | 89,69 | 94,07 |
| Nôm không PUA | 31 | 2,85% | 5,34% | 70,97% | 91,96 | 96,67 |
| Hán → tiếng Việt | 18 | 54,49% | 76,00% | 0% | 13,31 | 32,53 |
| Hoành phi (tập con Hán) | 11 | 64,66% | 88,31% | 0% | 4,67 | 20,38 |

- Nôm: 50 mẫu từ NomNaOCR validation (20 Lục Vân Tiên, 10 mỗi dị bản Kiều), seed 42; ghép nguyên văn theo trang với automa.json, loại các trường hợp mơ hồ và trùng nội dung trong tập chọn. Nhãn DATASET_UNVERIFIED; 5 mẫu có số thứ tự câu ở tham chiếu, giữ nguyên trong bảng chính. Không biết dữ liệu tiền huấn luyện của EraX.
- Hán: 23 bản dịch tham chiếu do AI hỗ trợ, 5 NEEDS_CONTEXT không đưa vào đánh giá; 18 AI_DRAFT (11 hoành phi, 7 câu DVSKTT), chưa kiểm định chuyên gia. Đây là đánh giá thăm dò; chỉ số tương đồng thấp không đồng nghĩa tất cả bản dịch sai nghĩa. EraX thường phiên âm Hán–Việt thay vì dịch nghĩa.
- 50/50 và 18/18 yêu cầu thành công, không truncation. Thành công API không phải độ chính xác.

## 12. End-to-end PaddleOCR → EraX

Nguồn: results/translation_e2e_nom/summary.json, results/translation_e2e_han/summary.json và predictions.jsonl tương ứng. 61/61 mẫu xử lý thành công, không OCR rỗng, không truncation, không lỗi API. GPU OCR Tesla T4, PP-OCRv5. Nôm: crop hình chữ nhật từ GT, viền trắng 8 px, cạnh dài tối đa 1280, giữ hướng ảnh; hoành phi: ảnh hoàn chỉnh (cạnh dài tối đa 1280). Cả hai gửi OCR theo hướng phải sang trái. So sánh với translation-only đúng cùng ID và tham chiếu.

| Tập (số mẫu) | Cấu hình | CER tiếng Việt | WER | Exact Match | BLEU | chrF |
|---|---|---:|---:|---:|---:|---:|
| Nôm (50) | Translation-only | 3,83% | 6,57% | 64% | 91,29 | 95,58 |
| Nôm (50) | OCR → EraX | 55,78% | 75,43% | 2% | 12,66 | 30,07 |
| Hoành phi (11) | Translation-only | 64,66% | 88,31% | 0% | 4,67 | 20,38 |
| Hoành phi (11) | OCR → EraX | 73,85% | 96,10% | 0% | 2,54 | 12,95 |

CER riêng của OCR trên nguyên văn: Nôm 59,54%, hoành phi 39,53% (raw, không chuẩn hóa giản/phồn). Không so trực tiếp với benchmark OCR toàn trang/13 ảnh hoành phi cũ vì phạm vi, tiền xử lý và tập mẫu khác. Không chạy 7 câu DVSKTT còn lại vì chưa căn chỉnh vùng ảnh. Lỗi OCR lan truyền xuống EraX; dịch nghĩa Hán còn có hạn chế riêng ngay cả trên nguyên văn đúng. Kết quả chữ Nôm ở cấp vùng chữ, không phải toàn trang hay camera video.

## 13. Trạng thái mở rộng

Benchmark OCR mở rộng và benchmark EraX đã có kết quả COMPLETE. Kiểm thử chức năng dịch được người dùng xác nhận; chưa có log kiểm thử cuối sau khi bổ sung các script đánh giá/tài liệu. Giữ riêng kết quả synthetic tracking cũ; không tuyên bố đã hoàn tất nghiên cứu T5 video thật. Cần chạy lại launcher mới, kiểm thử cuối, rà secret/tunnel và commit/push trước khi đóng nhánh demo.
