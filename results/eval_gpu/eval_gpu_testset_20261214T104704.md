# Kết quả đánh giá — trạng thái **UNVERIFIED**

> Có nhãn **UNVERIFIED**: kết quả chỉ mang tính tham khảo, không phải benchmark đã xác nhận.

| Trường | Giá trị |
|---|---|
| timestamp_utc | 2026-12-14T10:47:04+00:00 |
| git_sha | 07a09d1f91de402859907a3d094c55f65578d039 |
| git_dirty | True |
| labels | data/test-set/Label.txt |
| label_format | label_txt |
| split | test |
| n_images | 90 |
| max_side | original |
| huong | phai_sang_trai |
| normalization_configs | {'nfkc_ws': {'nfkc': True, 'strip_ws': True}, 'nfkc_ws_han': {'nfkc': True, 'strip_ws': True, 'han_only': True}, 'nfkc_ws_han_s2t': {'nfkc': True, 'strip_ws': True, 'han_only': True, 'to_traditional': True}} |
| info.backend | paddle |
| info.mock | False |
| info.device_label | GPU |
| info.requested_device | gpu:0 |
| info.actual_device | gpu:0 |
| info.gpu_name | Tesla T4 |
| info.nvidia_driver | 580.178.04 |
| info.cuda_runtime | 13.0 |
| info.paddle_version | 3.3.1 |
| info.paddleocr_version | 3.8.0 |
| info.models | {'detection': 'PP-OCRv5_server_det', 'recognition': 'PP-OCRv5_server_rec'} |

CER micro = tổng edit distance / tổng số ký tự ground truth. **raw** là metric chính (không chuẩn hóa); các cấu hình khác là metric phụ, không thay thế raw.

### Tổng

| nhóm | ảnh | lỗi | ký tự GT | raw | nfkc_ws | nfkc_ws_han | nfkc_ws_han_s2t | before_reversal_raw | coverage phiên âm (TB) |
|---|---|---|---|---|---|---|---|---|---|
| all | 90 | 0 | 13374 | 33.07% | 33.07% | 32.70% | 30.28% | 33.09% | 86.05% |

### Theo trạng thái nhãn

| nhóm | ảnh | lỗi | ký tự GT | raw | nfkc_ws | nfkc_ws_han | nfkc_ws_han_s2t | before_reversal_raw | coverage phiên âm (TB) |
|---|---|---|---|---|---|---|---|---|---|
| UNVERIFIED | 90 | 0 | 13374 | 33.07% | 33.07% | 32.70% | 30.28% | 33.09% | 86.05% |

### Theo điều kiện

| nhóm | ảnh | lỗi | ký tự GT | raw | nfkc_ws | nfkc_ws_han | nfkc_ws_han_s2t | before_reversal_raw | coverage phiên âm (TB) |
|---|---|---|---|---|---|---|---|---|---|
| blur | 15 | 0 | 2229 | 34.23% | 34.23% | 33.93% | 31.28% | 34.23% | 86.16% |
| exposure | 15 | 0 | 2229 | 32.12% | 32.12% | 31.82% | 29.49% | 32.12% | 85.83% |
| glare_noise | 15 | 0 | 2229 | 31.14% | 31.14% | 30.88% | 28.41% | 31.14% | 86.29% |
| original | 15 | 0 | 2229 | 31.63% | 31.63% | 31.15% | 28.73% | 31.63% | 86.41% |
| perspective | 15 | 0 | 2229 | 34.05% | 34.05% | 33.80% | 31.42% | 34.05% | 85.78% |
| rotate | 15 | 0 | 2229 | 35.26% | 35.26% | 34.65% | 32.36% | 35.35% | 85.81% |

`phien_am_coverage` là tỷ lệ chữ Hán tra được trong bảng phiên âm, **không phải độ chính xác**. `before_reversal_raw`: CER nếu ghép chuỗi các khung chưa đảo trong khung (phân tích tác động sắp thứ tự).
