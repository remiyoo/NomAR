# QA — hỏi đáp (bản cuối, 14/12/2026; số khớp `results/SUMMARY.md`)

**Đây có phải AR thời gian thực không?** Không. Snapshot AR là chụp → OCR → overlay gắn với khung đã chụp. Live AR (thử nghiệm) là theo dõi cục bộ bằng luồng quang học giữa các lần OCR theo chu kỳ 2 giây. Không nhận dạng trên mọi khung.

**OCR có chạy trên GPU không?** Có. Đã xác minh trên Tesla T4 (Kaggle): `actual_device: gpu:0`, `mock: false`, PaddlePaddle 3.3.1, PaddleOCR 3.8.0 (`docs/R1_VERIFICATION.md`). Xác minh dựa trên bộ nhớ GPU và PID tiến trình, không dùng profiler.

**Chụp ảnh và Live AR đã chạy trên thiết bị thật chưa?** Có, theo xác nhận của Human Reviewer: snapshot 28/28 (R2), Live AR 13/13 áp dụng (R3, mục gương N/A, ThinkPad L14 Gen 6, Windows 11 26H2, Edge 159, camera tích hợp 1920×1080). Agent không tự chạy trình duyệt hay camera. Ảnh snapshot trên GPU có trong `docs/img/`.

**CER là bao nhiêu?** Bộ 90 ảnh test-set (15 gốc + 75 biến thể): raw CER **33,07%**; chuẩn hóa `nfkc_ws_han_s2t` **30,28%**. Bộ 13 ảnh hoành phi chụp thực tế: raw **58,82%**. Mọi nhãn đều UNVERIFIED, nên chỉ mang tính tham khảo.

**Lỗi OCR chủ yếu là gì?** Thay thế ký tự chiếm 54,9% thao tác sửa, xóa 41,4%, chèn 3,6%. Nhiều thay thế là biến thể dạng chữ hoặc giản/phồn. Số liệu hiện có không tách được xóa do phát hiện hay do nhận dạng.

**Vì sao chuẩn hóa giảm CER khoảng 2,8 điểm?** Chênh lệch raw và `nfkc_ws_han_s2t` gộp nhiều phép chuẩn hóa: NFKC, bỏ khoảng trắng, chỉ giữ chữ Hán, giản→phồn. Không thể nói phần này hoàn toàn là giản/phồn.

**Số 27,52% lịch sử có còn đúng không?** Chưa tái lập. Phương pháp và bộ ảnh khác (cắt dòng theo GT, 60 ảnh). Không so trực tiếp với 33,07%.

**Phiên âm chính xác bao nhiêu?** Không đo độ chính xác phiên âm. Chỉ có `phien_am_coverage` là tỷ lệ chữ Hán tra được trong bảng (~86%). Âm đầu tiên của Unihan có thể là âm thuần Việt (源→nguồn).

**Độ trễ bao nhiêu?** Trên T4, 20 lượt đo mỗi cỡ, sau warm-up: `server_ms` median 75 ms (cạnh 480) đến 218 ms (cạnh 1280). Tổng phía client median 736 ms đến 1 626 ms qua URL công khai. Cỡ 1024 và 1280 phóng to từ ảnh nguồn 1000 px.

**`client_overhead_ms` là gì?** `request_total_ms − server_ms`. Gồm mạng, tunnel, mã hóa, phân tích JSON và phần xử lý phía client. Không phải độ trễ mạng riêng.

**Có so với CPU không?** Không có đối chứng CPU cùng môi trường, nên không tuyên bố tăng tốc. Số CPU cục bộ (~7 s) chỉ dùng để kiểm API.

**Theo dõi Live AR chính xác đến đâu?** Trên chuỗi tổng hợp từ ảnh thật, có ground truth biến đổi: sai số tâm 0,04 px (detector chính xác) và 0,95 px (detector nhiễu 3 px), so với 38,5 px cho baseline không theo dõi. Đây là SYNTHETIC; không phải accuracy trên video thật.

**Có đánh giá trên video thật không?** Chưa. Yêu cầu ≥3 clip thật của kế hoạch T5 không được thực hiện; đây là hạng mục hoãn có chủ đích (`docs/LIVE_AR_GATE.md`).

**Hợp nhất văn bản (temporal fusion) làm gì?** Ghép các kết quả OCR qua nhiều lần chụp bằng IoU, rồi hiển thị văn bản đa số của mỗi vùng. Trong thử nghiệm có 30% lần OCR trả sai chữ, cách này đúng 100% khung so với 67,9% khi chỉ hiển thị kết quả mới nhất (dữ liệu giả lập).

**Số 877 ms do người đo có phải benchmark không?** Không. Đó là số tay sơ bộ của Human Reviewer ở một lần kiểm; không trộn với benchmark.

**Vì sao có FakeBackend?** Để phát triển và kiểm giao diện offline. Kết quả gắn nhãn MOCK. Không dùng làm bằng chứng OCR hay GPU.

**Có fallback CPU không?** Chỉ khi đặt chủ động `NOMAR_DEVICE=cpu` hoặc `DEVICE="cpu"`, và kết quả gắn `CPU_FALLBACK`. Không tự chuyển CPU khi yêu cầu GPU.

**Dữ liệu gốc có bị sửa không?** Không. `data/`, `synth_images.py` và `requirements.txt` gốc giữ nguyên.

**URL tunnel có trong tài liệu không?** Không. URL là tạm thời, chỉ dùng khi chạy; không ghi vào repo.

**Gate nào đã đóng?** P0 Snapshot MVP: PASS. P1 Live AR chức năng: PASS trong phạm vi đóng băng. Nghiên cứu T5 đầy đủ: NOT_RUN / DEFERRED.
