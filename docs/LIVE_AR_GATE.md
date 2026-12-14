# Live AR gate (P1 — T5) — trạng thái 14/12/2026

Phạm vi: **theo dõi cục bộ Live AR (thử nghiệm)** nằm trên lớp snapshot đã đóng gate P0. Đây không phải nhận dạng liên tục trên mọi khung. Overlay được cập nhật theo chuyển động bằng luồng quang học cục bộ; OCR GPU chạy bất đồng bộ theo chu kỳ (mặc định 2 giây, tối đa một yêu cầu đang bay).

Nhãn: **IMPLEMENTED** (đã viết và có kiểm thử tự động) · **MEASURED_SYNTHETIC** (đo trên chuỗi tổng hợp có ground truth biến đổi chính xác) · **HUMAN_PENDING** (chờ Human Reviewer trên camera vật lý) · **NOT_RUN** · **BLOCKED**.

## Tiêu chí

| # | Tiêu chí (nguồn: yêu cầu của người dùng + plan §5.1) | Trạng thái | Bằng chứng |
|---|---|---|---|
| L1 | Camera preview liên tục (không chỉ ảnh đóng băng) | IMPLEMENTED; HUMAN_PENDING | `web/src/LiveAR.jsx` (vòng `requestAnimationFrame` vẽ video mỗi khung) |
| L2 | OCR GPU bất đồng bộ, không gửi chồng yêu cầu | IMPLEMENTED; kiểm logic **PASS** | `LiveController` (tối đa 1 yêu cầu đang bay, test "tối đa một yêu cầu OCR"); gửi qua `postFrame` có timeout |
| L3 | Theo dõi quang học cục bộ (không phụ thuộc thư viện ngoài) | IMPLEMENTED; **PASS** | `web/src/lib/tracker.js`: Lucas–Kanade pyramid + ước lượng similarity RANSAC; 7 test |
| L4 | Cập nhật hình học polygon theo chuyển động | IMPLEMENTED; **PASS** | `applyPoly` + biến đổi tích lũy; sai số 0,037 px (detector chính xác) trong `results/tracking/` |
| L5 | Bù trễ cho kết quả OCR đến muộn | IMPLEMENTED; **MEASURED_SYNTHETIC PASS** | ablation: 11,85 px (không bù) → 0,037 px (có bù), độ trễ 6 khung |
| L6 | Phát hiện mất theo dõi và tái bắt | IMPLEMENTED; **MEASURED_SYNTHETIC PASS** | nhiễu nhấp nháy 9 khung: `lost` 10 lần; kết quả mới được hiển thị sau 7 khung kể từ khi kết thúc đoạn mất (snapshot: 28 khung) |
| L7 | Bộ nhận dạng cũ không đè lên khung mới | IMPLEMENTED; **PASS** | kết quả của chuỗi đã reset bị loại (`chain_reset`); test "mất theo dõi" |
| L8 | Đối chiếu với baseline không theo dõi | **MEASURED_SYNTHETIC** | `results/tracking/eval_tracking_*.md`: snapshot IoU≥0,5 80,0% vs live 92,3% (cùng chuỗi, cùng lịch OCR) |
| L9 | Temporal fusion (ghép track, bỏ phiếu văn bản) | IMPLEMENTED; MEASURED_SYNTHETIC | OCR có 30% lần trả sai chữ (giả lập, tất định): đúng 100% khung theo bỏ phiếu, 67,9% nếu hiển thị kết quả mới nhất |
| L10 | Jitter (chỉ trên cảnh tĩnh) | MEASURED_SYNTHETIC | 0,001 px với nhiễu cảm biến ±3 mức xám; **không phải** đo jitter camera thật |
| L11 | Đo độ trễ khung theo dõi | MEASURED_SYNTHETIC | Node: TB 8,1 ms, p95 13,1 ms cho 480×270 (CPU, không phải trình duyệt) |
| L12 | Đo trên camera vật lý + GPU (overlay bám chữ khi chuyển động thật) | **HUMAN_PENDING** | `docs/R3_LIVE_AR_CHECKLIST.md` |
| L13 | Video overlay trên ≥3 clip thật, metrics JSON (plan T5 "Xong khi") | **NOT_RUN** | Chưa có clip thật có quyền sử dụng; `scripts/video_demo.py` chưa chạy. Không thay bằng clip tổng hợp mà không ghi rõ |
| L14 | Tracking accuracy trên ground truth thật | **NOT_RUN** | Chỉ có GT tổng hợp (biến đổi đã biết). Không tuyên bố accuracy trên video thật |

## Quyết định về cách gọi tên
- Được gọi: "Live AR (thử nghiệm) — theo dõi cục bộ" và "snapshot OCR có bù theo chuyển động".
- Không được gọi: "nhận dạng thời gian thực", "OCR liên tục trên mọi khung", "tracking accuracy" trên dữ liệu thật.
- `tracking_detector_iou` (đo trong ứng dụng) là độ nhất quán giữa track và detection, không phải độ chính xác tracking.

## Trạng thái tổng
- Mã và kiểm thử tự động: **PASS** (33 test frontend, gồm 13 test theo dõi/điều phối; test server/eval không đổi).
- Đo trên chuỗi tổng hợp: **PASS** cho L4–L9 trong điều kiện đã mô tả; giới hạn ở chuyển động mượt và đối tượng phẳng.
- Thiết bị thật: **HUMAN_PENDING** (L1, L2, L12). Gate Live AR **chưa đóng** cho tới khi L12 có xác nhận.
- Video thật và accuracy trên dữ liệu thật: **NOT_RUN** (L13, L14). Đây là giới hạn mà người phụ trách cần quyết định (xem báo cáo cuối).
- Snapshot P0 không bị ảnh hưởng: nhánh `snapshot-baseline-v1` giữ nguyên hành vi cũ; chế độ Live AR nằm ở một nhánh riêng trong `App.jsx`.
