# Đánh giá theo dõi Live AR (SYNTHETIC) — 2026-12-14T1237

> Chuỗi tổng hợp từ ảnh thật, ground truth biến đổi chính xác. Bộ phát hiện giả lập hoàn hảo hoặc có nhiễu. Đây là đánh giá thuật toán, **không** phải bằng chứng hiện trường hay camera.

Khung: 300 · độ trễ bộ phát hiện: 6 khung · chu kỳ khóa: 30 khung · tham chiếu: hình chữ nhật chú thích thủ công.

## detector_exact

| biến thể | khung có kết quả | center err TB (px) | center err p95 (px) | IoU TB | khung IoU≥0,5 | ghi chú |
|---|---|---|---|---|---|---|
| snapshot_static | 294/300 (98.0%) | 38.465 | 68.464 | 0.629 | 240/300 (80.0%) |  |
| live_no_comp | 277/300 (92.3%) | 11.851 | 19.681 | 0.797 | 277/300 (92.3%) | stale TB 6; lost 10 |
| live_full | 277/300 (92.3%) | 0.037 | 0.088 | 0.923 | 277/300 (92.3%) | stale TB 6 khung; lost 10; tracker–detector IoU 0.999 |

Thời gian mỗi khung (live_full, Node): TB 8.142 ms, p95 12.041 ms. Trạng thái: {"tracking":230,"tracking_pending":60,"lost":10}.

## detector_noise_3px

| biến thể | khung có kết quả | center err TB (px) | center err p95 (px) | IoU TB | khung IoU≥0,5 | ghi chú |
|---|---|---|---|---|---|---|
| snapshot_static | 294/300 (98.0%) | 38.423 | 67.956 | 0.629 | 240/300 (80.0%) |  |
| live_no_comp | 277/300 (92.3%) | 11.997 | 19.152 | 0.791 | 277/300 (92.3%) | stale TB 6; lost 10 |
| live_full | 277/300 (92.3%) | 0.947 | 1.934 | 0.895 | 277/300 (92.3%) | stale TB 6 khung; lost 10; tracker–detector IoU 0.952 |

Thời gian mỗi khung (live_full, Node): TB 7.93 ms, p95 12.381 ms. Trạng thái: {"tracking":230,"tracking_pending":60,"lost":10}.

## Jitter (cảnh tĩnh)

- độ lệch chuẩn dịch chuyển tâm: 0.001 px (194 khung có lớp phủ) — px (đã chuyển từ chuẩn hóa theo đường chéo khung)

## Hợp nhất văn bản (OCR nhiễu 30%)

- khung hiển thị đúng chữ, hợp nhất theo track: 1 (277 khung)
- khung hiển thị đúng chữ, dùng kết quả mới nhất: 0.679

## Mất theo dõi và tái bắt

- live_full: khung đến kết quả mới = 7
- snapshot_static: khung đến kết quả mới = 28
- số khung từ khi đoạn mất theo dõi kết thúc đến khi kết quả mới được HIỂN THỊ (khung khóa + độ trễ bộ phát hiện − cuối đoạn mất); null = không có

