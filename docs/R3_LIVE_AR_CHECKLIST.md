# R3 — Checklist Live AR trên camera vật lý + GPU (Human Reviewer)

Trạng thái: **HUMAN_PENDING**. Agent đã triển khai và kiểm thử tự động; không tự kiểm camera hay trình duyệt.
Thời gian ước tính: 20–30 phút. Cần: một thiết bị có camera sau, trình duyệt hiện đại, và URL backend GPU đang chạy (URL tạm, gửi trực tiếp, không ghi vào tài liệu hay commit).

## Chuẩn bị
1. Mở ứng dụng web local (`cd web && npm run dev -- --host`) từ máy có camera, hoặc dùng HTTPS (tunnel) nếu mở từ điện thoại. Camera chỉ chạy ở `localhost` hoặc HTTPS.
2. Nhập URL backend GPU vào ô URL, bấm **Kiểm tra server**. Dòng thông tin phải hiện `GPU`, không có nhãn MOCK.
3. Chuyển sang chế độ **Live AR (thử nghiệm)**.
4. Có sẵn một hoành phi hoặc ảnh in có chữ Hán lớn, cố định trên tường.

## Kiểm tra (ghi PASS / FAIL / NOT_TESTED kèm ghi chú)

| # | Bước | Kỳ vọng |
|---|---|---|
| R3-1 | Bấm **Bật Live AR**, cấp quyền camera | Preview chạy liên tục (video không bị đóng băng); trạng thái "đang theo dõi" |
| R3-2 | Giữ camera đứng yên hướng vào chữ, chờ ~3 giây | Có khung polygon đỏ bám đúng chữ; nhãn hiện văn bản và phiên âm |
| R3-3 | Di chuyển camera **chậm** sang trái/phải ~20 cm | Polygon **đi theo** chữ, không nhảy khỏi chữ quá 1–2 giây; nhãn không biến mất |
| R3-4 | Di chuyển camera **nhanh** rồi dừng | Polygon có thể mất vài khung; sau khi dừng phải bám lại trong vài giây |
| R3-5 | Che camera bằng tay 2–3 giây rồi bỏ tay | HUD chuyển sang "mất theo dõi – đang nhận dạng lại"; sau đó tái bắt và hiện lại polygon |
| R3-6 | Xoay camera khoảng 10–15° | Polygon xoay theo; không biến dạng bất thường |
| R3-7 | Quan sát HUD trong ~30 giây | "Đã gửi" tăng theo chu kỳ khoảng 2 giây; **không** gửi liên tục từng khung; "bỏ" không tăng liên tục |
| R3-8 | Tắt mạng/tunnel tạm (hoặc dùng URL sai) trong vài giây | Hiện thông báo lỗi rõ ràng; camera vẫn chạy; khi có lại thì tự phục hồi |
| R3-9 | Bấm **Tắt Live AR** | Đèn báo camera tắt (track đã dừng); không còn yêu cầu OCR mới |
| R3-10 | Chuyển về chế độ **Chụp ảnh (ổn định)** và chụp một khung | Chế độ snapshot hoạt động như trước (đã kiểm ở R2) |

## Ghi nhận bắt buộc
- Thiết bị, hệ điều hành, trình duyệt và phiên bản, camera trước/sau, độ phân giải camera hiển thị.
- Mức tải: mạng/tunnel (có/không), và các giá trị HUD `độ trễ OCR gần nhất` và `thời gian theo dõi mỗi khung` nếu đọc được.
- Từng bước FAIL: ảnh chụp màn hình hoặc mô tả ngắn.
- Nếu thực hiện được: **ảnh chụp màn hình** (hoặc video ngắn) của R3-2 và R3-3 lưu vào `docs/img/live_<thiết bị>_<bước>.png` — đây là bằng chứng hình ảnh mà gate Live AR cần.

## Điều không được kết luận từ checklist này
- Đây là kiểm thử vận hành trên một thiết bị, không phải đo accuracy. Không ghi "tracking accuracy" từ các quan sát này.
- Không tuyên bố "nhận dạng thời gian thực": OCR chạy theo chu kỳ, không trên mọi khung.

---

## Kết quả R3 — Human Reviewer (HUMAN_VERIFIED_PASS, 13/13 áp dụng; mục 12 N/A)

**Loại bằng chứng: xác nhận của Human Reviewer (human attestation).** Agent **không** thực hiện kiểm thử trình duyệt hoặc camera vật lý cho các mục này. Không có ảnh/video được lưu trong repo cho R3.

Môi trường được báo cáo: ThinkPad L14 Gen 6 · Windows 11 26H2 · Microsoft Edge 159.0.4402.55 · Integrated Camera 1920×1080 · frontend localhost · backend GPU thật (PaddleOCR trên Kaggle Tesla T4).

| # | Mục | Kết quả |
|---|---|---|
| 1 | Chế độ Live AR | PASS |
| 2 | Preview liên tục trong lúc OCR chạy | PASS |
| 3 | OCR ban đầu và căn polygon | PASS |
| 4 | Theo dõi tịnh tiến | PASS |
| 5 | Theo dõi xoay vừa phải | PASS |
| 6 | Theo dõi thay đổi tỷ lệ | PASS |
| 7 | Neo chữ và phiên âm | PASS |
| 8 | Phát hiện mất theo dõi | PASS |
| 9 | Tái bắt mục tiêu | PASS |
| 10 | Ổn định theo thời gian | PASS |
| 11 | Viewport dọc | PASS |
| 12 | Gương camera | **N/A — ngoài phạm vi đóng băng** (không thuộc Live AR; không tính vào kết quả) |
| 13 | Hồi quy chế độ snapshot | PASS |
| 14 | Dừng camera | PASS |

**Quyết định phạm vi (người phụ trách, khi chấp nhận bản hoàn thiện):** mục 12 "gương camera" được đánh dấu N/A cho Live AR, vì Live AR dùng camera sau và không có đường lật gương trong phạm vi đóng băng. Kết quả áp dụng được: 13/13 PASS (mục 1–11 và 13–14).

Đây không phải đo accuracy hay FPS trình duyệt. Số liệu 13/13 không thay thế bằng chứng hình ảnh hay video; hạn chế này được ghi trong `docs/LIMITATIONS.md`.
