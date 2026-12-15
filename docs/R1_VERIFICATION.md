# R1 — Verification GPU runtime (Kaggle, Tesla T4)

Trạng thái: **R1 PASS** cho tiêu chí smoke test GPU (có giới hạn ghi bên dưới).
Ngày: 14/12/2026 (UTC; log từ 09:56 đến 10:13 UTC). Nền tảng: **Kaggle** (không phải Colab) với 2 × Tesla T4, GPU đang dùng: `gpu:0`.
Bằng chứng: `results/evidence/r1_kaggle_tesla_t4_20261214/` (giải nén từ `nomar_evidence.zip`, 8 file JSON/TXT, không chứa URL tunnel).

Không lưu URL tunnel trong tài liệu này. Endpoint công khai là cấu hình tạm thời và không được commit.

## 1. Đối chiếu tiêu chí

| # | Tiêu chí (nguồn) | Bằng chứng | Kết quả |
|---|---|---|---|
| 1 | Git SHA khớp commit đã kiểm (`docs/AGENT_LOG.md`) | `git_sha.txt` = `07a09d1f91de402859907a3d094c55f65578d039`; commit tồn tại trong repo local và trên `origin/demo` | ✅ khớp |
| 2 | `nvidia-smi` trước cài đặt, GPU và driver | `nvidia_smi_before_install.txt`: Tesla T4 ×2, driver 580.178.04, CUDA 13.0, VRAM 15360 MiB, 0 MiB dùng | ✅ |
| 3 | Paddle/CUDA trong tiến trình mới | `paddle_cuda_check.json`: paddle 3.3.1, `compiled_with_cuda: true`, CUDA 13.0, cuDNN 9.13.0, `gpu_count: 2`, `default_device: gpu:0` | ✅ |
| 4 | Phiên bản đã ghim | `pip_freeze.txt`: `paddlepaddle-gpu==3.3.1`, `paddleocr==3.8.0`, `paddlex==3.8.0`, `opencc-python-reimplemented==0.1.7`, `fastapi==0.141.1`, `uvicorn==0.54.0`, `pillow==13.0.0`, `numpy==2.1.3` | ✅ (ghi nhận: `paddlepaddle-gpu` đã được chọn; không có `paddlepaddle` CPU đi kèm) |
| 5 | Thiết bị thực tế, không chỉ "có GPU" | `info_localhost.json`, `gpu_smoke_backend.json`: `requested_device: gpu:0`, `actual_device: gpu:0`, `device_label: GPU`; `device_evidence`: bộ nhớ GPU tăng 3 → 395 MiB, `nvidia_smi_own_process_mib: 392` | ✅ (xem giới hạn 2) |
| 6 | Suy luận thật, không MOCK | `gpu_smoke_backend.json`: `status: VERIFIED_GPU_INFERENCE`, `mock: false`, 3 lượt `inference_ms` = 84.9 / 55.9 / 55.2 | ✅ |
| 7 | Cấu hình model tường minh | `info`: `PP-OCRv5_server_det` + `PP-OCRv5_server_rec`; `use_doc_orientation_classify`, `use_doc_unwarping`, `use_textline_orientation` = false; `enable_mkldnn: null` (không áp dụng cho GPU) | ✅ |
| 8 | OCR qua localhost | `ocr_localhost.json`: 3 yêu cầu, `mock: false`, `backend: paddle`, text `神巨测`, score 0.8748, polygon nằm trong ảnh 461×164 | ✅ |
| 9 | OCR qua URL công khai | `ocr_public.json`: 3 yêu cầu, cùng kết quả; `request_total_ms` 320 / 195 / 180, `server_ms` 58 / 57 / 57 | ✅ |
| 10 | Không có fallback CPU im lặng | `actual_device` = `gpu:0`; không có `CPU_FALLBACK` trong bằng chứng | ✅ |
| 11 | Không TensorRT/FP16/HPI | `options` chỉ có det/rec + 3 cờ tắt; không có cờ nào khác | ✅ |

## 2. Giới hạn (giữ nguyên, không che)

1. **Log nvidia-smi trong lúc suy luận không được lưu**: cell 8 có gọi `nvidia-smi` nhưng output không nằm trong archive. Bằng chứng thay thế là `device_evidence` (bộ nhớ GPU trước/sau khởi tạo và PID-level `nvidia_smi_own_process_mib`). Nếu cần log nguyên văn thì chạy lại `nvidia-smi` lúc đang chạy server.
2. **Heuristic xác minh GPU**: `actual_device` dựa trên `is_compiled_with_cuda` + bộ nhớ GPU tăng và/hoặc PID của tiến trình. Đây là bằng chứng mạnh hơn bản trước (có số đo) nhưng không phải profiler của Paddle.
3. **Git SHA trên server không lộ qua API**: `/info` không trả SHA mã nguồn. Việc server chạy đúng `07a09d1f` được suy ra từ `git_sha.txt` do launcher ghi ngay sau clone, và từ việc mọi trường `/info` khớp với `info` trong bằng chứng. Không được tuyên bố SHA của server đang chạy nếu không đối chiếu được.
4. **Đây là một phiên Kaggle**, không phải Colab. Plan cho phép cả hai nhưng báo cáo phải ghi đúng nền tảng.
5. **Live /info và /ocr được kiểm lại vào 14/12/2026 bằng URL tạm**: các giá trị khớp bằng chứng. Kết quả suy luận lặp lại đúng điểm 0.8747808337 và polygon giống hệt.

## 3. Kết luận

R1 đạt tiêu chí smoke test GPU của T2/M1: inference PaddleOCR PP-OCRv5 thật trên Tesla T4, `actual_device` là GPU, không phải MOCK và không phải CPU fallback. Mọi con số benchmark GPU sau đây đều lấy từ phiên này.
