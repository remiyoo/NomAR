# Live AR — gate chức năng (P1) và trạng thái nghiên cứu T5 (cập nhật cuối 14/12/2026)

Tách ba trạng thái, không gộp:

1. **P1 Live AR functional acceptance: PASS** (chức năng theo phạm vi đã khóa).
2. **P1 T5 research evaluation completeness: NOT_RUN / DEFERRED** (một phần).
3. **P0 Snapshot MVP acceptance: PASS** (xem `docs/MVP_GATE.md`, độc lập với Live AR).

Nhãn bằng chứng: [HVA] Human Reviewer attestation · [AUTO] test tự động · [SYN] đo trên chuỗi tổng hợp (SYNTHETIC) · [ART] artifact trong repo.

## 1. Gate chức năng Live AR (phạm vi đóng băng)

| # | Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|---|
| F1 | Chế độ Live AR khởi động và hoạt động | PASS | [HVA] R3 #1 |
| F2 | Preview camera liên tục trong lúc OCR chạy | PASS | [HVA] R3 #2 |
| F3 | OCR ban đầu và căn polygon | PASS | [HVA] R3 #3 |
| F4 | Theo dõi tịnh tiến | PASS | [HVA] R3 #4 · [SYN] sai số 0,04 px (detector chính xác) |
| F5 | Theo dõi xoay vừa phải | PASS | [HVA] R3 #5 |
| F6 | Theo dõi thay đổi tỷ lệ | PASS | [HVA] R3 #6 · [SYN] phóng ±8% trong chuỗi |
| F7 | Neo văn bản và phiên âm vào vùng chữ | PASS | [HVA] R3 #7 |
| F8 | Phát hiện mất theo dõi | PASS | [HVA] R3 #8 · [AUTO] test "mất theo dõi" · [SYN] 10 lần trên đoạn nhiễu |
| F9 | Tái bắt mục tiêu | PASS | [HVA] R3 #9 · [SYN] hiển thị kết quả mới sau 7 khung |
| F10 | Ổn định theo thời gian | PASS | [HVA] R3 #10 |
| F11 | Viewport dọc | PASS | [HVA] R3 #11 |
| F12 | Gương camera | **N/A — ngoài phạm vi đóng băng** | [HVA] R3 #12 được đánh dấu N/A theo quyết định người phụ trách. Live AR dùng camera sau; không có đường lật gương trong phạm vi |
| F13 | Hồi quy snapshot | PASS | [HVA] R3 #13 · [ART] tag `snapshot-baseline-v1` |
| F14 | Dừng camera | PASS | [HVA] R3 #14 · mã: `stopAll()` dừng RAF, track, abort OCR, `MediaStreamTrack.stop()` |
| F15 | OCR không gửi chồng yêu cầu | PASS | [AUTO] "tối đa một yêu cầu OCR đang bay" |
| F16 | Kết quả OCR cũ không gắn vào khung mới | PASS | [AUTO] "bù trễ", "mất theo dõi" (kết quả đang bay bị loại) |
| F17 | Track không hiển thị với tọa độ cũ khi lịch sử hết hạn | PASS (sửa lỗi) | [AUTO] hồi quy đã chứng minh lỗi 79 px trước khi sửa; sau khi sửa: track bị gỡ |
| F18 | Temporal fusion không rò trạng thái giữa các mục tiêu | PASS | [AUTO] track reset khi chuỗi khởi động lại; track không khớp bị gỡ sau số lần OCR |
| F19 | Lỗi mạng không làm kẹt yêu cầu | PASS | [AUTO] "OCR thất bại giải phóng slot" |

Kết luận: **P1 Live AR functional acceptance: PASS** trong phạm vi đóng băng. Đây là xác nhận của người và kiểm thử tự động, không phải đo accuracy hay FPS trình duyệt.

## 2. Trạng thái nghiên cứu T5 (plan §T5) — NOT_RUN / DEFERRED

| Yêu cầu gốc của T5 | Trạng thái | Ghi chú |
|---|---|---|
| Đánh giá trên ≥3 clip video thật, video overlay và metrics JSON | **NOT_RUN / DEFERRED** | Chưa có clip thật có quyền sử dụng; `scripts/video_demo.py` chưa chạy trên clip thật |
| Tracking accuracy trên ground truth thật | **NOT_RUN / DEFERRED** | Chỉ có ground truth biến đổi tổng hợp trên ảnh thật |
| Jitter trên camera thật | **NOT_RUN / DEFERRED** | Chỉ đo trên cảnh tĩnh có nhiễu giả lập |
| `tracking_detector_iou` như độ nhất quán | Đã định nghĩa và đo (SYN) | Không gọi là accuracy |
| Đo thời gian đến overlay đúng đầu tiên trên clip có `gt_text` | **NOT_RUN / DEFERRED** | Không có clip có nguồn đáp án |

**Đây là phạm vi thu hẹp có chủ đích**, được người phụ trách quyết định. Không tuyên bố đã hoàn thành đầy đủ nghiên cứu T5 gốc.

## 3. Bằng chứng định lượng (SYNTHETIC — không phải accuracy video thật)
Chi tiết và mẫu số: `results/SUMMARY.md` mục 7 và `docs/METRICS.md`.
- Sai số tâm (khung có kết quả): baseline tĩnh 38,5 px · theo dõi không bù 11,9 px · theo dõi đầy đủ 0,04 px (detector chính xác) / 0,95 px (detector nhiễu 3 px).
- Khung IoU ≥ 0,5 trên toàn bộ 300 khung: baseline 80,0% · theo dõi đầy đủ 92,3%.
- Hiển thị kết quả mới sau mất theo dõi: 7 khung (baseline 28).
- Hợp nhất văn bản với 30% lần OCR sai: 100% khung đúng (bỏ phiếu) so với 67,9% (kết quả mới nhất).
- Thời gian mỗi khung theo dõi trên Node.js: TB 8,7 ms (không phải FPS trình duyệt).

## 4. Phạm vi gọi tên
- Được gọi: **Live AR (theo dõi cục bộ)**: camera liên tục, OCR GPU bất đồng bộ theo chu kỳ, overlay bù trễ theo chuyển động.
- Không được gọi: nhận dạng thời gian thực trên mọi khung; real-time tracking accuracy; FPS trình duyệt; kết quả trên video thật (chưa có).
