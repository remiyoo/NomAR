# R2 — Checklist kiểm camera AR trên thiết bị thật (người phụ trách, ~15 phút)

Trạng thái cuối cùng: **R2 HUMAN_VERIFIED_PASS (28/28, xác nhận của người)** — xem mục "Kết quả R2" bên dưới. Phần hướng dẫn dưới đây là quy trình kiểm đã dùng; agent không tự chạy trình duyệt hay camera.

## Chuẩn bị
1. Server giả (không cần GPU): `NOMAR_OCR_BACKEND=fake .venv\Scripts\python.exe -m uvicorn server.app:app --host 0.0.0.0 --port 8000`
   (hoặc URL cloudflared của backend GPU nếu R1 đã xong — ưu tiên để đạt MVP).
2. Web: `cd web && npm install && npm run dev -- --host` → mở `http://localhost:5173` trên chính máy có camera.
   - Camera chỉ chạy ở **secure context**: `localhost` hoặc HTTPS. Điện thoại truy cập `http://<IP-LAN>:5173` sẽ **bị chặn** camera → dùng HTTPS (ví dụ `cloudflared tunnel --url http://localhost:5173`) hoặc nút "Chụp bằng ứng dụng camera".
   - Nếu backend là `http://` mà web là HTTPS: bị chặn mixed content → dùng tunnel HTTPS cho backend.
3. Dán URL server vào ô trên cùng, bấm **Kiểm tra server** → ghi lại dòng thông tin (backend/thiết bị; FakeBackend sẽ hiện nhãn MOCK).

## Các bước kiểm (ghi PASS/FAIL + ghi chú)
| # | Việc | Mong đợi |
|---|---|---|
| 1 | Bấm **Bật camera**, cấp quyền | Thấy preview; dòng "Camera: đang chạy — <tên> · W×H · quyền: granted" |
| 2 | Hướng camera vào hoành phi/ảnh in có chữ Hán, bấm **Chụp và nhận dạng** | Hiện "Đang xử lý", video biến thành **ảnh đã chụp** kèm polygon + chữ + phiên âm |
| 3 | So polygon với chữ thật trên ảnh | Polygon nằm đúng vùng chữ (FakeBackend: 3 khung cố định theo tỷ lệ ảnh — chỉ kiểm khớp tỷ lệ, không kiểm nội dung) |
| 4 | Di chuyển camera trong lúc xem kết quả | Overlay **đứng yên cùng ảnh chụp** (không trôi trên video mới) |
| 5 | **Xóa kết quả**, rồi **Chụp tiếp** → chụp lần 2 | Quay lại preview, chụp được khung mới, kết quả cũ không còn |
| 6 | Đổi kích thước cửa sổ / xoay máy sang 2 tỷ lệ khác (vd. ngang 16:9 và dọc 9:16) rồi chụp | Overlay vẫn khớp ở cả hai tỷ lệ |
| 7 | Đổi Camera **Trước** | Xem trước lật gương; ảnh chụp + overlay **không** lật, chữ đọc đúng chiều |
| 8 | **Tắt camera** | Đèn camera của máy tắt (track đã stop) |
| 9 | Từ chối quyền camera (hoặc chặn ở biểu tượng ổ khóa) | Thông báo rõ về quyền, không treo |
| 10 | Tắt server rồi chụp | Thông báo lỗi tunnel/CORS/mất kết nối rõ ràng |
| 11 | **Tải ảnh lên** một ảnh, bấm Nhận dạng | Overlay khớp (fallback upload) |
| 12 | Di động: **Chụp bằng ứng dụng camera** | Ảnh chụp được nhận dạng tự động |
| 13 | Bấm **Xuất JSON** | Tải file JSON, không chứa URL server |

## Bằng chứng cần gửi
- Ảnh chụp màn hình bước 2–3 ở **hai tỷ lệ** (bước 6) → lưu vào `docs/img/` (tên `camera_<thiết bị>_<tỷ lệ>.png`) hoặc gửi cho agent.
- Ghi: thiết bị, hệ điều hành, trình duyệt + phiên bản, camera trước/sau, backend (MOCK hay GPU), thời điểm, bước FAIL (nếu có).
- Không cần/ không đưa URL tunnel vào ảnh hoặc file lưu trong repo.

Chỉ khi các bước 1–6 PASS trên thiết bị thật thì M2 mới được ghi `VERIFIED`. Camera giả của trình duyệt tự động không thay thế bước này.

---

## Kết quả R2 — Human Reviewer (14/12/2026)

**Trạng thái: `HUMAN_VERIFIED_PASS`**
**Loại bằng chứng: xác nhận của Human Reviewer (human attestation).** Agent **không** tự thực hiện kiểm thử trình duyệt hay camera vật lý; agent không có bằng chứng trực tiếp (ảnh/video) cho các bước này.

| Nhóm kiểm | Kết quả |
|---|---|
| Kết nối server GPU | 4/4 |
| OCR ảnh tĩnh (upload) | 6/6 |
| Camera vật lý và camera snapshot AR | 9/9 |
| Tính năng frontend bổ sung | 6/6 |
| Xử lý lỗi | 3/3 |
| **Tổng** | **28/28** |

Nội dung đã được Human Reviewer xác nhận: bật camera, xem trước, chụp khung hình, khung hình được đóng băng, overlay OCR hiển thị trên khung đã chụp, chụp lặp lại, tắt camera.

Backend trong phiên kiểm: remote GPU (Kaggle, Tesla T4), chạy PaddleBackend, không MOCK. Xem `docs/R1_VERIFICATION.md`.

### Giới hạn bắt buộc phải giữ
- **(Ghi tại thời điểm R2)** Không có ảnh chụp màn hình hay video nào được thu thập. *Cập nhật sau đó:* có bốn ảnh trong `docs/img/` — hai ảnh snapshot GPU (hai bố cục viewport) và hai ảnh MOCK chỉ để kiểm giao diện; xem `docs/img/README.md`. Không có video. Tiêu chí T3 "Xong khi" và gate MVP yêu cầu bằng chứng hình ảnh lưu trong repo (`docs/img/` hoặc `results/evidence/`). Hạng mục này **chưa đạt** về mặt hình thức; xem `docs/MVP_GATE.md`.
- Không ghi nhận riêng việc kiểm **hai tỷ lệ khung hình/viewport** và **camera trước/mirror** trong 28 mục đã báo cáo; cần Human Reviewer xác nhận riêng nếu gate yêu cầu.
- Nền tảng cụ thể (thiết bị, hệ điều hành, trình duyệt, phiên bản) **chưa được ghi trong bản báo cáo này**; cần bổ sung.

### Độ trễ do Human Reviewer đo tay (sơ bộ, KHÔNG phải benchmark chính thức)
Các giá trị nhập tay (ms): 811, 777, 1100, 900, 800. Trung bình 877,6 · median 811 · min 777 · max 1100. Số này không đến từ script, không có cỡ ảnh/số lượt chuẩn, và không được trộn vào T6. Số benchmark chính thức là `results/bench_gpu/`.

---

## Đối chiếu R2 (cập nhật 14/12/2026, phiên hoàn thiện)
- R2 (28/28) là xác nhận của Human Reviewer cho chế độ snapshot. Môi trường cụ thể của R2 **chưa được ghi**; môi trường được ghi đầy đủ nằm trong R3 (`docs/R3_LIVE_AR_CHECKLIST.md`).
- Ảnh được lưu trong repo cho snapshot: `docs/img/camera_gpu_landscape.png` và `camera_gpu_portrait.png` (GPU, hai bố cục viewport). Hai ảnh `fake_*.png` là MOCK, không dùng làm bằng chứng GPU.
- Trạng thái cuối cùng của M2 xem `docs/MVP_GATE.md`.
