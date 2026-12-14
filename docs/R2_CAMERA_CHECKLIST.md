# R2 — Checklist kiểm camera AR trên thiết bị thật (người phụ trách, ~15 phút)

Trạng thái hiện tại: **camera thật `NOT_RUN`**. Code T3 đã build/lint/unit-test (20 test logic thuần) nhưng **chưa có ai chạy UI trong trình duyệt**; kết quả dưới đây là bằng chứng cần bạn tạo.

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
