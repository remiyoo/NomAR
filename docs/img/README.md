# Bằng chứng hình ảnh (docs/img)

| File | Backend | Nội dung | Dùng làm bằng chứng cho |
|---|---|---|---|
| `camera_gpu_landscape.png` | **GPU** (paddle 3.3.1, Tesla T4, `gpu:0`) | Camera tích hợp 1920×1080 → khung 1280×720; polygon khớp chữ `光被四表` | M2: chụp → OCR → overlay khớp frame; bố cục ngang |
| `camera_gpu_portrait.png` | **GPU** | Cùng khung chụp, bố cục hẹp (viewport dọc) | M2: viewport thứ hai (cùng tỷ lệ 16:9 khung hình, khác tỷ lệ viewport) |
| `fake_camera.png` | **MOCK** (FakeBackend) | Kiểm giao diện; nhãn MOCK hiển thị | **Không** dùng làm bằng chứng OCR/GPU |
| `fake_upload.png` | **MOCK** (FakeBackend) | Kiểm luồng upload; nhãn MOCK | **Không** dùng làm bằng chứng OCR/GPU |

Ghi chú: bằng chứng thị giác do agent đọc trực tiếp từ ảnh; xác nhận vận hành thiết bị thật vẫn là của Human Reviewer (R2, 28/28). Khung hình hai ảnh GPU cùng tỷ lệ 16:9, nên chưa có bằng chứng về tỷ lệ khung hình khác.
