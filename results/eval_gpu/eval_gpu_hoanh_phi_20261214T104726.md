# Kết quả đánh giá — trạng thái **UNVERIFIED**

> Có nhãn **UNVERIFIED**: kết quả chỉ mang tính tham khảo, không phải benchmark đã xác nhận.

| Trường | Giá trị |
|---|---|
| timestamp_utc | 2026-12-14T10:47:26+00:00 |
| git_sha | 07a09d1f91de402859907a3d094c55f65578d039 |
| git_dirty | True |
| labels | data/nom/label.csv |
| label_format | nom_csv |
| split | test |
| n_images | 13 |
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
| all | 13 | 0 | 51 | 58.82% | 58.82% | 58.82% | 52.94% | 117.65% | 87.18% |

### Theo trạng thái nhãn

| nhóm | ảnh | lỗi | ký tự GT | raw | nfkc_ws | nfkc_ws_han | nfkc_ws_han_s2t | before_reversal_raw | coverage phiên âm (TB) |
|---|---|---|---|---|---|---|---|---|---|
| UNVERIFIED | 13 | 0 | 51 | 58.82% | 58.82% | 58.82% | 52.94% | 117.65% | 87.18% |

### Theo điều kiện

| nhóm | ảnh | lỗi | ký tự GT | raw | nfkc_ws | nfkc_ws_han | nfkc_ws_han_s2t | before_reversal_raw | coverage phiên âm (TB) |
|---|---|---|---|---|---|---|---|---|---|
| hoanh_phi | 13 | 0 | 51 | 58.82% | 58.82% | 58.82% | 52.94% | 117.65% | 87.18% |

`phien_am_coverage` là tỷ lệ chữ Hán tra được trong bảng phiên âm, **không phải độ chính xác**. `before_reversal_raw`: CER nếu ghép chuỗi các khung chưa đảo trong khung (phân tích tác động sắp thứ tự).
