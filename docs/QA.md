# QA — hỏi đáp (khớp `results/SUMMARY.md`, cập nhật 14/12/2026)

**Đây là AR thời gian thực không?** Không. Là camera snapshot AR: OCR sau khi chụp, overlay gắn với đúng khung đã chụp. Tracking liên tục là mở rộng (P1), chưa triển khai.

**OCR có chạy trên GPU không?** Có. Đã xác minh trên Tesla T4 (Kaggle): `actual_device: gpu:0`, không MOCK, PaddlePaddle 3.3.1, PaddleOCR 3.8.0 (`docs/R1_VERIFICATION.md`). Lưu ý: bằng chứng là số đo bộ nhớ GPU và PID, không phải profiler; nvidia-smi nguyên văn trong lúc suy luận chưa được lưu.

**Camera đã chạy trên thiết bị thật chưa?** Có, theo xác nhận của Human Reviewer: 28/28 kiểm tra (`HUMAN_VERIFIED_PASS`). Agent không tự kiểm. Chưa có ảnh/video lưu trong repo, nên gate M2 vẫn chưa đạt về hình thức.

**CER là bao nhiêu?** Trên 90 ảnh `test-set` (15 gốc + 75 biến thể), raw CER **33,07%**, chuẩn hóa giản→phồn **30,28%**. Nhãn UNVERIFIED nên chỉ tham khảo. Trên 13 ảnh hoành phi chụp thực tế: raw **58,82%**.

**Vì sao CER cao?** Phân tích lỗi: thiếu ký tự là lỗi chủ đạo (xóa 41% thao tác sửa); một phần là khác dạng chữ giản/phồn (~2,8 điểm); một số khung không khớp số annotation; ảnh chụp thực tế khó hơn ảnh trong bộ test.

**Số 27,52% lịch sử có còn đúng không?** Chưa tái lập. Phương pháp khác (cắt dòng theo GT, 60 ảnh). Không so trực tiếp với 33,07%.

**Vì sao có ký tự sai giữa phồn và giản?** Model thường trả dạng giản (赐, 业, 陈), trong khi nhãn giữ phồn (賜, 業, 陳). Đây là lỗi quy ước; chuẩn hóa s2t giảm được phần này.

**Độ trễ bao nhiêu?** Trên GPU T4, 20 lượt đo mỗi cỡ, sau warm-up: thời gian server median 75 ms (cạnh 480) đến 218 ms (cạnh 1280); tổng phía client median 736 ms đến 1 626 ms qua URL công khai. Cỡ 1024 và 1280 phóng to từ ảnh nguồn 1000 px.

**`client_overhead_ms` là gì?** `request_total_ms − server_ms`: gồm tunnel, mạng, mã hóa, phân tích JSON. Không phải độ trễ mạng riêng; chưa đo tách.

**Có so với CPU không?** Chưa có đối chứng CPU cùng môi trường. Số CPU cục bộ (~7 s) chỉ để kiểm API, không dùng để so.

**Số 877 ms do người đo có phải benchmark không?** Không. Đó là số tay sơ bộ của Human Reviewer (mean 877,6; median 811); không trộn với bảng benchmark.

**Vì sao có FakeBackend?** Phát triển và test offline. Kết quả gắn nhãn MOCK; không dùng làm bằng chứng OCR hay GPU.

**Có fallback CPU không?** Chỉ khi đặt `NOMAR_DEVICE=cpu` hoặc `DEVICE="cpu"`, và gắn `CPU_FALLBACK`. Không tự chuyển CPU khi yêu cầu GPU.

**Thứ tự đọc có đúng không?** Đúng cho hoành phi một dòng; bố cục nhiều cột/khung có thể đọc sai. Trên bộ đánh giá, tác động không đáng kể, nhưng trên một số ảnh thực tế thì có.

**Dữ liệu gốc có bị sửa không?** Không. `data/`, `synth_images.py`, `requirements.txt` gốc giữ nguyên. Số liệu được tạo ra từ bản sao chỉ đọc.

**URL tunnel có trong tài liệu không?** Không. URL tạm thời chỉ dùng để gọi API lúc chạy; không được ghi vào repo.
